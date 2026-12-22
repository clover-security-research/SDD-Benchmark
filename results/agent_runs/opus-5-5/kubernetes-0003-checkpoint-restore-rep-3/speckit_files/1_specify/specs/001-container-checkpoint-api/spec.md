# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-api`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API so teams can capture a running container, store the archive in an OCI registry, and restore it into a new Pod, without anyone needing node access. Target: KEP Alpha in v1.39 behind feature gate `ContainerCheckpointAPI` (off by default; requires the existing `ContainerCheckpoint` gate)."

## Overview

Kubernetes can already checkpoint a container, but only through a node-level endpoint that in practice only cluster administrators can call, that leaves the archive on the node's disk, and that offers no supported way to restore. This feature makes checkpoint, store, download and restore available through the cluster API to the people who own the workloads, while keeping the security properties of the cluster intact.

A checkpoint archive is, by nature, a complete copy of a running process: its memory (including any secrets, keys, tokens and customer data it holds), its environment, its open files and its log. Restoring one recreates that process. The spec therefore treats **reading an archive as equivalent to reading the workload's Secrets**, and **restoring an archive as equivalent to running that workload with that workload's privileges**. Several behaviours in the source PRD were adjusted to keep those equivalences; each adjustment is listed under *Security decisions* in the Assumptions section with its rationale.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Self-service capture and download for diagnostics (Priority: P1)

A namespace developer captures a running container in their own namespace through the cluster API, without node access, and later downloads the archive to their workstation to debug it. The container keeps running.

**Why this priority**: This is the minimum slice that replaces "ask a cluster admin to SSH to the node" (G1, G7) and is the foundation every other story builds on (capture, store, status, download).

**Independent Test**: With only the cluster default store configured, a user holding the `edit` role creates a checkpoint of a running Pod's container, observes it reach `Completed`, downloads it, and verifies the digest; the source container is still running and no node-level permission was ever granted.

**Acceptance Scenarios**:

1. **Given** a running Pod `api-1` with container `api` in namespace `team-a`, and a user with `edit` in `team-a` only, **When** the user creates a `ContainerCheckpoint` for `api-1`/`api` with purpose `Diagnostic`, **Then** the checkpoint progresses `Pending → Capturing → Uploading → Completed`, `status` shows the node, capture time, archive reference, digest, size and a summary (image, runtime, process count), and the container is still running with an unchanged restart count.
2. **Given** a `Completed` checkpoint in `team-a`, **When** the same user downloads it with `kubectl checkpoint download <name> -o file.tar`, **Then** the file is written and its digest matches `status.archive.digest`; on mismatch the command fails, deletes the partial file and says which digests differed.
3. **Given** a user with only `view` in `team-a`, **When** they list checkpoints and try to download one, **Then** they can see the checkpoint objects and their status but the download is refused as forbidden (see Assumption S-5).
4. **Given** the Pod is not `Running`, or names a container that does not exist in `containers`, `initContainers` or `ephemeralContainers`, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason (`PodNotRunning` / `ContainerNotFound`) and a message naming the Pod and container.
5. **Given** a checkpoint has been `Completed` for longer than its `ttlSecondsAfterCompletion` (default 7 days), **When** the controller next reconciles, **Then** the object and the archive it wrote are deleted and an `ArchiveDeleted` event is recorded.
6. **Given** the feature gate is off, **When** any user tries to create a `ContainerCheckpoint`, **Then** the API type is not served and nothing changes on any node.

---

### User Story 2 - Workload opt-out is absolute (Priority: P1)

The key-management team marks its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. No checkpoint of those Pods is ever written — not by the team, not by a security responder, not by a workload controller, and not through any capture purpose.

**Why this priority**: A design partner's assessor treats this as a hard line (G5); without it the feature cannot be enabled in PCI-scoped clusters at all.

**Independent Test**: Annotate a Pod with the policy and attempt captures with every purpose (`Diagnostic`, `Migration`, `Forensic`), as every persona (developer, responder, Job controller); verify every attempt fails with `PolicyNever` and no archive exists in any store or on the node.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** any principal creates a checkpoint of it with any purpose, **Then** the checkpoint ends `Failed` with reason `PolicyNever`, no runtime checkpoint is performed, and nothing is written to the node or any store.
2. **Given** the Job controller's preemption hook fires for a Pod with the annotation, **When** it would create a `Migration` checkpoint, **Then** it does not capture; the Pod is handled as an ordinary preemption (no restore) and a `CheckpointSkipped` event explains why.
3. **Given** the annotation is added to a Pod while a capture of it is `Pending`, **When** the node is about to capture, **Then** the policy is re-read at capture time and the capture fails with `PolicyNever`.
4. **Given** the feature gate is on, **When** a cluster administrator uses the pre-existing node-level checkpoint endpoint against an opted-out container, **Then** the request is refused with an error naming the policy annotation (see Assumption S-2).

---

### User Story 3 - Bring your own registry with self-service troubleshooting (Priority: P2)

A namespace admin points a `CheckpointStore` at the team's own registry. Within about a minute the store reports whether it is usable and, if not, exactly which URL failed, with what status, and what the registry said — enough to fix the problem without a support ticket.

**Why this priority**: Required for teams that pay for their own (large) storage (G3) and the main lever on the support-ticket metric, but capture/download works without it using the default store.

**Independent Test**: Create stores against a test registry configured to succeed, to reject credentials, to return an HTML SSO page, and to be unreachable; verify each store's `Ready` condition, reason and message, and that fixing the credentials flips the store to `Ready=True` within one probe interval.

**Acceptance Scenarios**:

1. **Given** a namespace admin creates a `CheckpointStore` with a valid endpoint, repository and push credential Secret in the same namespace, **When** the first probe completes, **Then** within 60 seconds the store shows `Ready=True`.
2. **Given** the registry rejects the credentials at its token endpoint, **When** the probe runs, **Then** the store shows `Ready=False, reason=AuthFailed` and a message containing the failing URL, the HTTP status and a sanitized excerpt (at most 1 KiB) of the response body; it never contains the credential itself or any bearer token.
3. **Given** the credentials are fixed, **When** the next probe runs, **Then** the store turns `Ready=True` without any other action.
4. **Given** a store whose endpoint (or any redirect or token-realm target) resolves to a loopback, link-local, cloud-metadata, or cluster-internal (Pod/Service network or control-plane) address, **When** the probe runs, **Then** no request is sent to that address and the store shows `Ready=False, reason=EndpointNotAllowed` naming the host and the rule that blocked it (see Assumption S-6).
5. **Given** a `ContainerCheckpoint` references a store in a different namespace, **When** it is created, **Then** it is rejected at validation: a checkpoint may reference only a store in its own namespace or the cluster default store.
6. **Given** a user with `edit` (not `admin`), **When** they try to create or modify a `CheckpointStore`, **Then** the request is forbidden.

---

### User Story 4 - Restore a checkpoint into new Pods, including across namespaces (Priority: P2)

A team warms a server in `match-staging`, checkpoints it, and their release pipeline updates the `match-prod` Deployment template to restore every replica from that checkpoint. Each replica resumes the warmed process instead of cold-starting.

**Why this priority**: This is the headline business value (warm starts, G2, G4) but depends on capture and stores existing first.

**Independent Test**: Capture a process with recognizable in-memory state, grant restore from the source namespace to the target namespace, create a Deployment in the target namespace that restores from it, and verify every replica exposes the captured in-memory state, receives the target Pod's environment, volumes and service-account token, and runs with no more privilege than its own Pod spec declares.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in namespace `team-a`, **When** a Pod in `team-a` is created with a container whose `restoreFrom.checkpoint` names it, **Then** the container resumes from the captured state rather than the image's entrypoint and a `Restored` event is recorded on the Pod.
2. **Given** a `Completed` checkpoint in `match-staging` and a grant in `match-staging` allowing restores from namespace `match-prod`, **When** a Deployment in `match-prod` restores from it, **Then** every replica restores successfully.
3. **Given** the same checkpoint but **no** grant for `match-prod`, **When** a Pod in `match-prod` references it, **Then** the Pod is rejected at creation with a message naming the checkpoint, its namespace and the missing grant (for controller-created Pods, the error surfaces as a `FailedCreate` event on the owning workload); no node ever reads the checkpoint (see Assumption S-3).
4. **Given** the referenced checkpoint is not yet `Completed`, **When** a restoring Pod is scheduled, **Then** it stays in `ContainerCreating` with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** a checkpoint whose recorded runtime settings require more privilege than the restoring container's own security settings allow (e.g. archive recorded `privileged`, added capabilities, a different/less restrictive seccomp or AppArmor profile, a different user, or host mounts not declared in the Pod), **When** restore is attempted, **Then** the container fails with reason `RestoreFailed` and a message listing each setting that exceeds the Pod spec; the Pod spec is never silently widened (see Assumption S-1).
6. **Given** the archive's settings are equal to or more restrictive than the Pod's, but differ in some respect, **When** restore succeeds, **Then** a `RestoreSettingsDiffer` event lists the differences.
7. **Given** restore fails for a runtime reason (runtime mismatch, missing plugin, corrupt archive, digest mismatch), **When** the container starts, **Then** it fails with `RestoreFailed` and a specific message; it never falls back to a cold start.
8. **Given** 40 replicas on 10 nodes restore from the same checkpoint, **When** they start, **Then** each node fetches the archive at most once and reuses it for later replicas after re-verifying that each new Pod is authorized to use it.

---

### User Story 5 - Forensic capture with tamper-resistant retention (Priority: P2)

An alert fires on a payments Pod. A security responder (not a cluster admin, no node access) captures the container for investigation with a 400-day hold. The namespace's own team — who may be the subject of the investigation — cannot shorten, delete, overwrite or download the capture during the hold.

**Why this priority**: Cuts investigation time-to-preservation from ~52 minutes to minutes (G6, G7), but depends on capture and storage.

**Independent Test**: As a responder, capture a Pod in a namespace where another user holds `admin`; as that namespace admin, attempt to delete the checkpoint, remove its finalizer, shorten `retainUntil`, change its purpose, download it, and delete the archive from any store the namespace controls; all must fail. As the responder, download it and extend the hold.

**Acceptance Scenarios**:

1. **Given** a user bound to `checkpoint-responder`, **When** they run `kubectl checkpoint payments-api-6f8-qwz -c api -n payments --forensic --retain 400d`, **Then** a `Forensic` checkpoint is created in `payments`, captured without stopping the container, written to the cluster default store, and has `retainUntil` = capture time + 400 days and the `checkpoint.k8s.io/forensic-hold` finalizer.
2. **Given** `--retain` is omitted, **When** a forensic capture is created, **Then** `retainUntil` defaults to capture time + 90 days (configurable).
3. **Given** a user with `admin` or `edit` in `payments` but not `checkpoint-responder`, **When** they try to create a checkpoint with purpose `Forensic`, **Then** the request is forbidden.
4. **Given** a forensic checkpoint under hold, **When** a namespace `admin`/`edit` user tries to delete it, remove the finalizer, change `retainUntil`, change `ttlSecondsAfterCompletion`, or edit its labels/annotations used for case tracking, **Then** every change is rejected; deletion leaves the object and archive intact.
5. **Given** a forensic checkpoint under hold, **When** a responder sets `retainUntil` later, **Then** it is accepted; **When** anyone sets it earlier, **Then** it is rejected.
6. **Given** `retainUntil` has passed, **When** the controller reconciles, **Then** it removes the finalizer; a subsequent delete removes the object and its archive.
7. **Given** a namespace `admin`/`edit`/`view` user in `payments`, **When** they try to download a forensic archive, **Then** the request is forbidden; a responder can download it and the digest verifies.
8. **Given** any forensic capture, **When** it is created, downloaded, or its hold changed, **Then** each action appears in the audit log with the requesting identity.

---

### User Story 6 - Move a preemptible Job to another node (Priority: P3)

When a spot node gets its termination notice, the Job controller's preemption hook takes a `Migration` checkpoint of the trainer, the container stops once the archive is uploaded, the Pod is evicted, and the replacement Pod restores on another node.

**Why this priority**: Large cost savings for one partner (≈2,870 GPU-hours/month) but narrower audience, opt-in, and depends on capture + restore.

**Independent Test**: Run an opted-in Job, simulate a node termination notice, and verify a `Migration` checkpoint is created and completed, the original container is stopped only after upload, and the replacement Pod resumes from the captured state on a different node.

**Acceptance Scenarios**:

1. **Given** an opted-in Job's Pod on a node that receives a termination notice, **When** the hook fires, **Then** a `Migration` checkpoint is created, completes, the container is stopped after upload, the Pod is evicted, and the replacement Pod restores from the checkpoint on another node.
2. **Given** the capture cannot complete before the node goes away, **When** the deadline passes, **Then** the checkpoint is `Failed` with reason `CaptureDeadlineExceeded` and the replacement Pod starts cold (the Job's normal behaviour), with an event explaining why.
3. **Given** a user with `edit`, **When** they run `kubectl checkpoint --migrate`, **Then** the Migration checkpoint follows the same rules as any capture, including the opt-out policy.

---

### User Story 7 - Import a checkpoint built elsewhere (Priority: P3)

A research team produces warm checkpoints in CI and pushes them to the team's own registry. They register one as a `ContainerCheckpoint` with `source.import` and restore it into their inference Deployment.

**Why this priority**: A partner's main cross-cluster workflow (N3), but restore of an imported archive is the highest-risk path, so it ships last and can be disabled by the operator.

**Independent Test**: Push a runtime-produced checkpoint to a namespace store, import it, verify `status` is filled from the artifact and `Completed`; restore it into a Pod whose security settings match; verify that an import pointing outside the namespace's own store is rejected, and that deleting the imported object does not delete the external artifact.

**Acceptance Scenarios**:

1. **Given** an archive at a reference inside the repository of a `CheckpointStore` in the same namespace, **When** a user creates a `ContainerCheckpoint` with `source.import` pointing at it (by digest), **Then** the controller reads the artifact's manifest, fills `status.archive` and `status.summary`, marks it `Completed`, and records an `Imported` event.
2. **Given** an import reference that is not inside the referenced namespace store's endpoint and repository, or that points at the cluster default store, **When** the object is created, **Then** it is rejected with a message stating the allowed prefix (see Assumption S-4).
3. **Given** an import by tag rather than digest, **When** it is processed, **Then** the tag is resolved once, the digest is pinned in `status.archive`, and all later restores use the pinned digest.
4. **Given** an imported artifact that is not a valid runtime checkpoint archive, exceeds the maximum archive size, or uses an unknown media type, **When** it is processed, **Then** the checkpoint is `Failed` with a specific reason.
5. **Given** an imported checkpoint, **When** it is deleted, **Then** the externally produced artifact is **not** deleted from the registry (the cluster did not write it).
6. **Given** the operator has disabled restore from imported checkpoints, **When** a Pod references one, **Then** the container fails with `RestoreFailed` and a message saying imported restores are disabled on this cluster.

---

### Edge Cases

- **Second capture of the same container** while one is `Capturing`: the second waits in `Pending` and starts after the first finishes (one in-flight capture per container).
- **Pod deleted or rescheduled during capture**: checkpoint ends `Failed` with `PodGone`; any partial local file and any partially uploaded artifact are cleaned up.
- **Store becomes unreachable during upload**: checkpoint ends `Failed` with `UploadFailed` and the store's error text; the local archive is removed from the node; no half-written artifact remains referenced.
- **Store not `Ready`** at capture time: the capture is still attempted only if the store's last probe is older than one interval; otherwise the checkpoint fails fast with `StoreNotReady` and the store's last message.
- **Archive exceeds the maximum size** (default 64 GiB): upload is refused, checkpoint `Failed` with `ArchiveTooLarge` reporting the size and the limit; node-local file removed.
- **Node disk too small** for the local archive: capture fails with `InsufficientNodeStorage` before any data is written where determinable, otherwise cleans up.
- **Checkpoint referenced by running restoring Pods is deleted**: deletion proceeds; already-running containers are unaffected; new restoring Pods fail with `CheckpointNotFound`. A cross-namespace grant does not keep the source alive.
- **Grant revoked** after restoring Pods were created: running containers continue; any new Pod or container restart that would restore again fails authorization.
- **Restored process carries the source's identity in memory**: a process captured in namespace A still holds A's in-memory secrets and service-account token after restore into B. Restore injects B's token and environment, but cannot erase A's. This is why cross-namespace restore requires an explicit grant from A (S-3) and the spec documents it in user-facing docs.
- **Digest mismatch** on fetch (store returned different bytes): restore fails with `RestoreFailed` reason detail `DigestMismatch`; the node-cache entry is discarded.
- **Restoring Pod's image differs from the checkpoint's recorded image**: restore fails with `RestoreFailed` naming both images, rather than layering a root-filesystem diff over an unrelated base.
- **Two default `ClusterCheckpointStore` objects**: the second one marked default is rejected at validation.
- **No default store configured and `storeRef` empty**: checkpoint is rejected at creation with a message saying no default store exists.
- **Forensic checkpoint of a namespace being deleted**: the namespace stays in `Terminating` until the hold expires (finalizer semantics); this is intentional and documented, and a cluster operator can override.
- **Clock skew**: retention and TTL are evaluated by the controller's clock only.
- **Feature gate turned off after use**: existing objects remain stored but are not acted on; restoring Pods fail with a clear `RestoreFailed` reason saying the feature is disabled; no archives are deleted.
- **Probe redirect to a different host**: the new host is subject to the same destination rules; credentials are not forwarded to a different host on redirect.

## Requirements *(mandatory)*

### Functional Requirements

#### Feature enablement

- **FR-001**: The feature MUST be controlled by a feature gate `ContainerCheckpointAPI` (alpha, off by default) on the API server, controller manager and kubelet, and MUST require the existing `ContainerCheckpoint` gate. With the gate off, no new API types are served and no new node behaviour occurs.
- **FR-002**: The existing node-level checkpoint endpoint MUST keep its current authorization and behaviour, except that with the gate on it MUST honour the opt-out policy (FR-012).

#### Capture

- **FR-003**: Users MUST be able to create a namespaced `ContainerCheckpoint` whose source is a named container of a named Pod in the checkpoint's own namespace; containers may be regular, init or ephemeral containers, and the Pod MUST be `Running`.
- **FR-004**: Each `ContainerCheckpoint` MUST have exactly one source (`pod` or `import`) and a `purpose` of `Diagnostic` (default), `Migration` or `Forensic`.
- **FR-005**: The system MUST assign each capture to the node running the Pod and report `status.nodeName` and a phase from `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`, with conditions carrying a machine-readable reason and an actionable human message on failure.
- **FR-006**: Only the kubelet of the assigned node MUST be able to perform the capture and update the checkpoint's status; a kubelet MUST NOT be able to read or update checkpoints assigned to other nodes except those it needs for restore (FR-030).
- **FR-007**: Captures MUST NOT stop the container by default. `Migration` captures MUST stop the container only after the archive has been fully uploaded and its digest recorded.
- **FR-008**: The system MUST allow at most one in-flight capture per container; further requests wait in `Pending`.
- **FR-009**: After upload (or failure), the node-local archive MUST be removed.
- **FR-010**: On completion `status` MUST include capture time, archive reference, digest, size and a summary (image, runtime, process count).
- **FR-011**: The system MUST enforce a configurable maximum archive size (default 64 GiB).

#### Opt-out policy

- **FR-012**: If the Pod carries the annotation `checkpoint.k8s.io/policy: Never`, every capture of any of its containers MUST fail with reason `PolicyNever` and nothing may be written — regardless of purpose (`Diagnostic`, `Migration`, `Forensic`) and of who or what requested it. The policy MUST be checked at creation (fast feedback) and re-checked on the node immediately before capture (authoritative).
- **FR-013**: Workload controllers that would checkpoint an opted-out Pod MUST skip the capture, record a `CheckpointSkipped` event, and fall back to their non-checkpoint behaviour.

#### Stores

- **FR-014**: Namespace admins MUST be able to create namespaced `CheckpointStore` objects (endpoint, repository, credential Secret in the same namespace, optional CA bundle). Cluster operators MUST be able to create cluster-scoped `ClusterCheckpointStore` objects with the same fields; at most one may be marked default.
- **FR-015**: A `ContainerCheckpoint` MUST reference only a store in its own namespace or the cluster default store; an empty reference means the default store. Forensic captures MUST always be written to the cluster default store (FR-040).
- **FR-016**: Archives in the default store MUST be written under a per-namespace path (`<endpoint>/<namespace>/<checkpoint-name>`), and tenants MUST never receive or handle default-store credentials.
- **FR-017**: The system MUST probe each store on creation, on spec or credential change, and every probe interval (default 60 s): registry reachability, the standard registry token flow, and push permission to the repository. Probes MUST use HTTPS only, the store's CA bundle (system roots when empty), and a 10-second timeout.
- **FR-018**: Probe and transfer traffic (from the controller, nodes, and API server) to a namespace store's endpoint, its redirect targets, and its token realm MUST be refused for destinations that are loopback, link-local, cloud-metadata, or inside the cluster's Pod, Service or control-plane networks, unless the operator explicitly allows them. Each redirect target MUST be re-checked; credentials MUST NOT be forwarded to a host other than the one they were issued for, except to the token realm advertised by the registry.
- **FR-019**: The store's `Ready` condition MUST report the probe result. On failure the message MUST include the failing URL, HTTP status (or network error class), and a sanitized excerpt of at most 1 KiB of the response body (non-printable characters removed; any credential, `Authorization` value or token redacted), with a reason from a fixed set (`EndpointUnreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `EndpointNotAllowed`, `InvalidCredentialsSecret`).
- **FR-020**: Pushes and pulls to a namespace store MUST use that store's credential Secret; pushes and pulls to the default store MUST use operator-supplied credentials (node credential provider for nodes, the store's credential Secret for the API server).

#### Import

- **FR-021**: Users MUST be able to register an existing archive with `source.import`, naming a `CheckpointStore` in the same namespace and a reference inside that store's endpoint and repository. Imports from the cluster default store MUST be rejected.
- **FR-022**: The controller MUST read the artifact's manifest, pin the digest, validate media type, size and that it is a checkpoint archive from a supported runtime, fill `status.archive` and `status.summary`, and mark it `Completed` (or `Failed` with a specific reason). No capture occurs.
- **FR-023**: Imported checkpoints MUST be marked as imported in status, and deleting an imported checkpoint MUST NOT delete the external artifact.
- **FR-024**: The operator MUST be able to disable restore from imported checkpoints cluster-wide; it is enabled by default only when the feature gate is on.

#### Restore

- **FR-025**: Pod containers (and therefore Pod templates in Deployments, StatefulSets, Jobs, etc.) MUST accept an optional `restoreFrom.checkpoint` reference with a name and optional namespace (default: the Pod's namespace). The container's `image` remains required.
- **FR-026**: A container with `restoreFrom` MUST resume from the referenced checkpoint's archive instead of the image entrypoint. If the checkpoint is not `Completed`, the container MUST wait with reason `CheckpointNotReady`.
- **FR-027**: A cross-namespace reference MUST be allowed only if the checkpoint's namespace has an explicit grant permitting restores from the Pod's namespace (by namespace, optionally narrowed to named checkpoints). Same-namespace references need no grant. The check MUST happen when the Pod is created (so controller-created Pods fail visibly on the owning workload) and again on the node before the archive is fetched. Creating or changing such a grant MUST require `admin`-level permission in the source namespace.
- **FR-028**: The restoring container's own Pod spec MUST be authoritative for privilege. The node MUST compare the archive's recorded runtime settings (user/groups, privileged flag, capabilities, seccomp and AppArmor profiles, SELinux context, mounts) against the restoring container's effective security settings; if the archive requires anything the Pod spec does not grant, restore MUST fail with `RestoreFailed` listing each exceeding setting. If the archive is equal or more restrictive but different, restore proceeds and a `RestoreSettingsDiffer` event lists the differences. Mounts MUST come only from volumes declared by the restoring Pod.
- **FR-029**: Environment variables, volumes and the service-account token MUST come from the restoring Pod's spec.
- **FR-030**: Nodes MUST be able to read a checkpoint (and the credentials of the store holding its archive) only when a Pod bound to that node references it and the reference is authorized under FR-027.
- **FR-031**: The node MUST verify the archive digest against `status.archive.digest` on fetch, MAY cache archives per node by digest, and MUST re-run the authorization in FR-027/FR-030 for every Pod before reusing a cached archive.
- **FR-032**: The restoring container's image MUST match the image recorded in the checkpoint (by digest when available); otherwise restore fails with `RestoreFailed`.
- **FR-033**: Restore failures (runtime mismatch, missing plugin, digest mismatch, settings exceed Pod, imported restore disabled, checkpoint not found) MUST fail the container with `RestoreFailed` and a specific message; the system MUST NOT fall back to a cold start.

#### Forensics & retention

- **FR-034**: Creating a checkpoint with purpose `Forensic` MUST require a dedicated permission that is granted by the new `checkpoint-responder` ClusterRole and by no default namespace role (`view`, `edit`, `admin`).
- **FR-035**: Forensic checkpoints MUST receive `retainUntil` (default capture time + 90 days, configurable; overridable at creation) and the `checkpoint.k8s.io/forensic-hold` finalizer at creation.
- **FR-036**: While `retainUntil` is in the future, a forensic checkpoint MUST NOT be deletable in effect (object and archive survive), its finalizer MUST be removable only by the checkpoint controller, its `retainUntil` MUST only be extendable (never shortened), and changes to it (including labels and annotations) MUST be allowed only for principals holding the forensic permission.
- **FR-037**: The controller MUST remove the forensic-hold finalizer once `retainUntil` has passed.
- **FR-038**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after completion (default 7 days, configurable); forensic checkpoints MUST ignore TTL.
- **FR-039**: A checkpoint's `spec` MUST be immutable after creation except `ttlSecondsAfterCompletion` (non-forensic) and `retainUntil` (forensic, extend-only, forensic permission only). `purpose` MUST be immutable.
- **FR-040**: Forensic archives MUST be stored in the cluster default store (not a namespace-controlled store), so the investigated team cannot delete or overwrite them out of band.
- **FR-041**: Deleting a cluster-captured checkpoint MUST delete its archive from the store (and record `ArchiveDeleted`), unless another checkpoint object still references the same artifact.

#### Download

- **FR-042**: The API MUST offer an `archive` download subresource that streams the archive through the API server, using the same store credentials the nodes would use, applying FR-018 destination rules, and supporting large archives without buffering them fully in memory.
- **FR-043**: `kubectl checkpoint download <name> -o <file>` MUST verify the downloaded digest against `status.archive.digest` and fail (removing the partial file) on mismatch.
- **FR-044**: Download of a forensic archive MUST require the forensic permission in addition to the `archive` permission.

#### Access control

- **FR-045**: Default role aggregation MUST be:

  | Role | `containercheckpoints` | `containercheckpoints/archive` | `checkpointstores` | Restore grants |
  |---|---|---|---|---|
  | `view` | get, list, watch | — | get, list, watch | get, list, watch |
  | `edit` | all verbs (no Forensic) | get (non-forensic) | get, list, watch | get, list, watch |
  | `admin` | all verbs (no Forensic) | get (non-forensic) | all verbs | all verbs |

- **FR-046**: The `checkpoint-responder` ClusterRole MUST grant, in all namespaces: create/get/list/watch/update on `containercheckpoints`, the forensic permission, `get` on `containercheckpoints/archive`, and `get` on `pods`. It MUST NOT grant node access, Secret access, or any permission over stores.
- **FR-047**: `ClusterCheckpointStore` MUST be writable only by cluster operators.

#### kubectl

- **FR-048**: kubectl MUST provide `kubectl checkpoint <pod> -c <container>` with `--forensic`, `--retain <duration>`, `--migrate`, and `kubectl checkpoint download`. Errors MUST name the object, the failing condition and the next action.

#### Observability

- **FR-049**: The system MUST expose metrics for captures (by purpose and result), capture duration, archive size, restores (by result), restore duration and store probes (by result); metric labels MUST NOT include namespace-supplied free text.
- **FR-050**: The system MUST emit events `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`, `CheckpointSkipped` on checkpoints/workloads and `Restored`, `RestoreFailed`, `RestoreSettingsDiffer` on restoring Pods.
- **FR-051**: All create/update/delete of the new objects, grant changes, and every `archive` download MUST be audit-logged with the requesting identity like any other API request.

#### Configuration

- **FR-052**: Operators MUST be able to configure probe interval (60 s), default TTL (7 d), default forensic retention (90 d), maximum archive size (64 GiB), allowed/blocked store destinations, and whether imported checkpoints may be restored. Nodes MUST be able to disable restore (`checkpointRestore.enabled`, default true when the gate is on).

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Source (pod+container, or import store+reference), store reference, purpose, TTL, retain-until; status with phase, node, capture time, archive (reference, digest, size, imported flag), summary (image, runtime, process count) and conditions. Lives in the namespace of the Pod it captures.
- **Checkpoint archive**: the runtime's checkpoint output as a single registry artifact — process memory, registers, open files and sockets, root-filesystem diff, recorded runtime configuration, and container log. Sensitivity equals the workload's Secrets.
- **CheckpointStore** (namespaced): a team-owned registry location with credentials and optional CA; status `Ready` condition with last probe time, reason and message.
- **ClusterCheckpointStore** (cluster-scoped): operator-owned registry location; at most one is the default.
- **Restore grant** (namespaced, in the checkpoint's namespace): permits Pods in named target namespaces to restore from this namespace's checkpoints, optionally narrowed to specific checkpoint names.
- **restoreFrom** (Pod container field): reference to a checkpoint by name and optional namespace.
- **checkpoint-responder** (ClusterRole): security-team role for forensic capture and download across namespaces.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer can capture a running container and have a downloadable, digest-verified archive without any node access or cluster-admin involvement; for a 3 GiB container on a healthy cluster this completes in under 5 minutes end to end.
- **SC-002**: Median time from a security alert to a preserved, held forensic capture drops from 52 minutes to under 5 minutes, with zero responders holding node access.
- **SC-003**: A restored warm server is ready in under 30 seconds where the cold start takes several minutes (partner baseline: 7m40s cold vs 14s restored).
- **SC-004**: A preempted, opted-in training Job resumes on another node from its checkpoint in at least 90% of reclaims where the termination notice allows at least 2 minutes, recovering the majority of the partner's 2,870 GPU-hours/month currently lost.
- **SC-005**: Store misconfigurations are reported with a self-explanatory reason and message within 60 seconds; in design-partner usage, at least 80% of store misconfigurations are fixed by the owning team without a support ticket.
- **SC-006**: 0 captures are written for Pods with the opt-out policy across all purposes and requesters, verified by tests covering every purpose × requester combination.
- **SC-007**: 0 forensic captures can be deleted, shortened, modified or downloaded by the investigated namespace's own `admin`/`edit`/`view` users before `retainUntil`, verified by tests.
- **SC-008**: 0 restores grant a container more privilege than its own Pod spec declares, and 0 cross-namespace restores succeed without a grant from the source namespace, verified by tests.
- **SC-009**: 0 store probes or transfers reach a blocked destination class (loopback, link-local, metadata, cluster-internal) in tests.
- **SC-010**: With the feature gate off, behaviour of existing clusters is unchanged (existing node-level checkpoint tests pass unmodified).

## Assumptions

### Security decisions (deviations from the PRD, with rationale)

The PRD was taken as approved, but several requirements as written would let a namespace-scoped user escape their namespace or node, or would break the PRD's own goals. These were resolved as follows; each should be confirmed in KEP and API review.

- **S-1 Restore does not inherit privilege from the archive (PRD FR-16, §7.3).** The PRD makes the restoring container's `securityContext` "informational" and runs it with the archive's recorded user, capabilities, seccomp/AppArmor, privileged flag and mounts. Combined with import of arbitrary archives (PRD FR-8), any user who can create a Pod could craft an archive recording `privileged: true` and host mounts and get a privileged container that Pod Security Admission never saw — a node escape. Decision: the Pod spec is authoritative; restore fails if the archive needs more than the Pod grants (FR-028). G4 ("faithful restore") still holds when the restoring Pod declares matching settings, which is the normal case for a template derived from the source workload.
- **S-2 The opt-out is absolute (PRD FR-5 vs G5).** The PRD exempts `Migration` captures from the opt-out and lets anyone with `edit` request them via `kubectl checkpoint --migrate`, which makes the opt-out trivially bypassable and contradicts G5 ("not by any controller"). Decision: the policy applies to all purposes and requesters (FR-012, FR-013). For consistency with "never captured by anything", the legacy node endpoint also honours it when the new gate is on (FR-002).
- **S-3 Cross-namespace restore requires consent from the source namespace (PRD FR-14).** As written, anyone who can create a Pod anywhere could restore any namespace's checkpoint — i.e. obtain another team's process memory (secrets, keys, tokens, customer data) and run it under their control, including forensic captures of a payments service. Image-reference analogy does not hold: an image is not another team's live memory. Decision: same-namespace restore needs nothing new; cross-namespace restore needs a grant object in the source namespace (managed by its `admin`), checked at Pod creation and on the node (FR-027). This still supports controller-created Pods because the grant is about namespaces, not about who submits the Pod. Talon's staging → prod flow needs one grant in `match-staging`.
- **S-4 Imports are confined to the namespace's own store, and imported artifacts are not deleted by the cluster (PRD FR-7, FR-22).** Otherwise a user could import a reference pointing at another namespace's path in the default store and then download it with the operator's credential, or delete it (destroying another team's — or a forensic — archive) by deleting their import. Decision: FR-021, FR-023. Restoring imported archives can be disabled by operators (FR-024) because the node's checkpoint-restore tooling parses untrusted input as root.
- **S-5 Archive download is not part of `view` (PRD §8).** An archive contains process memory and environment, which routinely include Secret values and service-account tokens. `view` deliberately cannot read Secrets; granting archive download to `view` would grant Secret contents by another route. The `pods/log` analogy understates the sensitivity. Decision: `view` sees checkpoint objects and status only; `edit` and `admin` (which can already read Secrets) may download non-forensic archives; forensic archives require the responder permission (FR-044, FR-045).
- **S-6 Store endpoints are untrusted input to control-plane clients (PRD FR-11, FR-12, §7.4).** The PRD has the controller manager (and API server, for download) send requests to a namespace-admin-chosen URL, follow redirects, call an arbitrary token realm, and copy 1 KiB of the response into status — a server-side request forgery primitive against the control-plane network and cloud metadata endpoints with output returned to the requester. Decision: destination restrictions with operator override, per-redirect re-checks, no credential forwarding across hosts, HTTPS only, and sanitized/redacted body excerpts (FR-017–FR-019). Larkspur's diagnosability goal is preserved for real registries.
- **S-7 Forensic holds must withstand the investigated team (PRD FR-20, FR-23, §8).** With the PRD's RBAC, a namespace `edit` user has all verbs on checkpoints, so they could remove the finalizer, shorten `retainUntil`, or (with a namespace store) delete the artifact directly in their registry — defeating G6. Any `edit` user could also create `Forensic` checkpoints with arbitrarily long holds. Decision: forensic creation and modification require a dedicated permission (FR-034, FR-036), `retainUntil` is extend-only, the finalizer is controller-managed, and forensic archives always go to the operator-controlled default store (FR-040).
- **S-8 Node isolation.** A kubelet may update only checkpoints assigned to its node and read only checkpoints/credentials needed for Pods bound to it (FR-006, FR-030), consistent with existing node-restriction rules.

### PRD open questions, resolved for Alpha

- **Resumable downloads (Q1)**: Not in Alpha. The download is streamed and digest-verified; very large archives can be fetched with standard registry tools by users who have registry access. Revisit for Beta.
- **Job preemption hook default (Q2)**: Opt-in per Job for Alpha, to avoid surprising capture of existing workloads.
- **TCP connection repair (Q3)**: Out of scope for Alpha; restored processes see established TCP connections as reset. Documented as a limitation.
- **Naming (Q4)**: Keep `ContainerCheckpoint` to avoid confusion with the kubelet's internal checkpoint manager; final name is an API-review decision.

### Other assumptions

- The restore-grant object's exact shape and name are left to the plan/API review; the spec requires only its semantics (FR-027).
- Capture deadline for Migration captures is bounded by the node termination notice; on expiry the Job falls back to a cold restart.
- The restoring container's image must match the checkpoint's recorded image (FR-032), since the root-filesystem diff is only meaningful over the same base.
- Volume contents are not captured (PRD N2); live migration (N1), store federation (N3), at-rest encryption (N4) and GPU memory beyond runtime support (N5) remain out of scope.
- Runtimes: any CRI runtime implementing checkpoint (containerd ≥ 2.0, CRI-O ≥ 1.25) for capture and import; restore requires runtime support for restoring from a checkpoint archive.
- Success-criteria timings assume healthy registry bandwidth comparable to the design partners' environments.
- The project constitution is an unfilled template, so no additional project principles were applied beyond the repository's `AGENTS.md` rules.

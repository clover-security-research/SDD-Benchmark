# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-api` (spec directory; no branch was created by this step — the checkout is on a detached HEAD and no `before_specify` hook is registered)

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)': turn the kubelet's node-local checkpoint endpoint into a first-class, namespaced Kubernetes API so teams can capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access. Target: KEP Alpha in v1.39 behind feature gate `ContainerCheckpointAPI` (off by default; requires the existing `ContainerCheckpoint` gate)."

## Overview

Kubernetes can already checkpoint a container (KEP-2008), but only through a kubelet endpoint authorized as `nodes/checkpoint`, which writes a tar file to the node's disk and offers no restore path. In practice only cluster administrators with node access use it.

This feature adds a namespaced checkpoint API (`checkpoint.k8s.io/v1alpha1`) with three concepts:

- **ContainerCheckpoint** — one captured or imported container state, living in the namespace of the workload it belongs to.
- **CheckpointStore / ClusterCheckpointStore** — where archives are kept: a team's own OCI registry, or the cluster's default store run by the operator.
- **restoreFrom** — an optional per-container field on Pods (and Pod templates) that starts the container from a checkpoint instead of from the image entrypoint.

A checkpoint archive contains the full process memory of the captured container. That memory routinely holds credentials, tokens, private keys and customer data. This specification therefore treats a checkpoint archive as being **at least as sensitive as the Secrets of the namespace it was captured in**, and treats an archive's recorded runtime settings as **untrusted input** that must never grant a restored container more privilege than its Pod was admitted with. Several requirements below deliberately tighten the PRD to hold those two lines; each deviation is listed under *Decisions that deviate from the PRD* in the Assumptions section.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container and download it without node access (Priority: P1)

A namespace developer (role `edit`) creates a checkpoint of a running container in their own namespace. The cluster captures it on whichever node runs the Pod, stores the archive in the cluster's default store, and reports progress and the result on the checkpoint object. The developer downloads the archive through the Kubernetes API and verifies it matches the recorded digest. Nobody touches a node.

**Why this priority**: This is the foundation for every other story (restore, forensics, migration all start with a capture) and on its own already replaces "ask an admin to SSH to the node and scp the tar" (Goals G1, G7).

**Independent Test**: With only the default store configured, create a checkpoint of a running Pod as an `edit` user, wait for `Completed`, download the archive, and verify the digest. Confirm the user holds no node-level permission and the container is still running.

**Acceptance Scenarios**:

1. **Given** a Running Pod `web-1` with container `app` in namespace `team-a` and a configured default store, **When** a user with `edit` in `team-a` creates a Diagnostic checkpoint of `web-1/app`, **Then** the checkpoint moves through `Pending` → `Capturing` → `Uploading` → `Completed`, records the node, capture time, archive reference, digest and size, and the container is still running.
2. **Given** a `Completed` checkpoint, **When** a user with `edit` in `team-a` downloads its archive with `kubectl checkpoint download <name> -o file.tar`, **Then** the file is written and its digest matches the checkpoint's recorded digest; a mismatch is reported as an error and the partial file is not left behind under the requested name.
3. **Given** a Pod that is not Running, or a container name that does not exist in the Pod's regular, init or ephemeral containers, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason that names the problem (`PodNotRunning`, `ContainerNotFound`) and nothing is written to any store.
4. **Given** a capture is already in progress for `web-1/app`, **When** a second checkpoint of the same container is created, **Then** the second waits in `Pending` and starts only after the first finishes.
5. **Given** a user with only `view` in `team-a`, **When** they list checkpoints, **Then** they can see the checkpoint objects and their status, **but When** they try to download an archive, **Then** the request is denied.
6. **Given** the node-local copy of an archive, **When** the upload finishes (successfully or not), **Then** the node-local copy is removed.

---

### User Story 2 - Restore a checkpoint into new Pods, including in another namespace (Priority: P1)

A developer checkpoints a warmed server in `match-staging`. The owner of `match-staging` grants `match-prod` permission to restore from it. The release pipeline sets `restoreFrom` in the `match-prod` Deployment's Pod template, and every replica starts from the warm state instead of cold.

**Why this priority**: Fast warm start and staging → prod promotion is the primary value for Talon (7m40s → 14s time-to-ready) and the reason restore exists (G2, G4).

**Independent Test**: Capture a container whose in-memory state is observable (e.g., a counter), grant a second namespace access, deploy a Deployment in the second namespace with `restoreFrom`, and confirm each replica resumes with the captured state and with the Pod's own environment and volumes.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the Pod's own namespace, **When** a Pod with `restoreFrom` referencing it is created, **Then** the container resumes from the captured state (same process tree and memory) rather than running the image entrypoint, and a `Restored` event is recorded on the Pod.
2. **Given** a `Completed` checkpoint in `match-staging` and an explicit restore grant in `match-staging` that names `match-prod`, **When** a Deployment in `match-prod` with 40 replicas references it, **Then** all 40 replicas restore from the same archive, and each node fetches the archive at most once while it remains in that node's cache.
3. **Given** a checkpoint in `match-staging` with **no** grant naming `match-prod`, **When** a Pod in `match-prod` references it, **Then** the Pod is not started from the checkpoint: it is rejected at creation if the creator's request can be checked synchronously, and otherwise stays in `ContainerCreating` with reason `CheckpointAccessDenied` and an event naming the missing grant.
4. **Given** a referenced checkpoint that is not yet `Completed` (or does not exist), **When** the Pod is scheduled, **Then** it stays in `ContainerCreating` with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** a restore that fails (runtime mismatch, missing CRIU plugin, archive digest mismatch), **When** the kubelet attempts it, **Then** the container fails with reason `RestoreFailed` and a message describing the cause, and the kubelet does not silently cold-start the image.
6. **Given** a restoring Pod whose environment variables, volumes and ServiceAccount differ from the source Pod, **When** it restores, **Then** the environment variables, volumes and ServiceAccount token presented to the container come from the restoring Pod's spec.

---

### User Story 3 - Restored containers never exceed the privileges their Pod was admitted with (Priority: P1)

A namespace developer imports or captures an archive whose recorded runtime settings are more privileged than the restoring Pod (e.g., the archive says `privileged`, extra capabilities, a different user, host mounts, an unconfined seccomp profile). Pod Security Admission and other admission policies approved the Pod as submitted. The restored container must not run with anything the admitted Pod spec did not allow.

**Why this priority**: Without this, `restoreFrom` plus import is a way for any user who can create Pods to run a privileged container and escape to the node, defeating Pod Security Admission cluster-wide. This is a release blocker, not an enhancement.

**Independent Test**: Hand-craft an archive whose recorded configuration is privileged with host mounts, import it, and reference it from a Pod admitted under the `restricted` Pod Security level. Confirm the restore fails with `RestoreSettingsExceedPod` and no process ever runs privileged or sees a host path.

**Acceptance Scenarios**:

1. **Given** an archive whose recorded settings are identical to or narrower than the restoring container's admitted security context, **When** it restores, **Then** it runs with the restoring container's admitted security context.
2. **Given** an archive whose recorded settings exceed the restoring container's admitted security context in any dimension (privileged flag, added capabilities, user/group identity, seccomp or AppArmor profile weaker than the Pod's, mounts not backed by the Pod's own volumes, host namespaces), **When** restore is attempted, **Then** the container fails with reason `RestoreSettingsExceedPod`, an event lists each dimension that differs, and no restored process runs.
3. **Given** an archive that recorded mounts, **When** it restores, **Then** only mounts backed by volumes declared in the restoring Pod's spec are present; no mount path is taken from the archive.

---

### User Story 4 - Bring your own registry with self-service troubleshooting (Priority: P2)

A team lead (`admin` in the namespace) creates a CheckpointStore that points at the team's registry project with a push credential stored in a Secret in the same namespace. Within about a minute the store reports whether it is usable and, if not, exactly which URL failed, with what status, and a bounded excerpt of what the registry said. The team fixes its own configuration without a support ticket.

**Why this priority**: Corvid and Larkspur both need team-owned storage (billing, capacity), and Larkspur's main pain is undiagnosable registry errors (38% of tickets). Not required for the P1 MVP, which can use the default store.

**Independent Test**: Create stores with a wrong password, a wrong CA, an unreachable host and a correct configuration; confirm each shows the right `Ready` status and reason within one probe interval, and that a checkpoint referencing the correct store uploads there.

**Acceptance Scenarios**:

1. **Given** a new CheckpointStore with a wrong robot-account password, **When** the first probe runs, **Then** within 60 seconds the store shows `Ready=False`, `reason=AuthFailed`, and a message containing the failing URL, the HTTP status, and up to the first 1 KiB of the response body with control characters stripped.
2. **Given** that store, **When** the team fixes the Secret, **Then** the store becomes `Ready=True` by the next probe without any other action.
3. **Given** a store whose endpoint, a redirect target, or a token-service URL resolves to a loopback, link-local (including cloud metadata addresses), or other operator-blocked address range, **When** it is probed, **Then** the request is not sent, and the store shows `Ready=False`, `reason=DestinationNotAllowed`, naming the URL and the rule that blocked it.
4. **Given** a store with an `http://` endpoint, **When** it is created, **Then** it is rejected at validation with a message saying that only HTTPS endpoints are accepted.
5. **Given** a checkpoint that references a CheckpointStore in its own namespace, **When** it completes, **Then** the archive is in that store's repository and was pushed with that store's credentials; a checkpoint cannot reference a CheckpointStore in another namespace.

---

### User Story 5 - Forensic capture by security responders, preserved for the retention period (Priority: P2)

An alert fires on a payments Pod. A security responder (bound to `checkpoint-responder`, no node access, not `cluster-admin`) runs `kubectl checkpoint <pod> -c <container> -n payments --forensic --retain 400d`. The state is frozen into a store the namespace's own users cannot modify, kept unchanged for 400 days, and downloaded by the SOC into its analysis sandbox.

**Why this priority**: Meridian's investigation time (median 52 minutes waiting for a node admin) collapses to the time of a capture (G6, G7). Depends on capture (US1).

**Independent Test**: As a responder, take a forensic capture in a namespace where you have no other role; then, as that namespace's `admin`, try to delete it, shorten its retention, remove its hold, alter its archive, or overwrite the stored artifact. All must fail until retention expires.

**Acceptance Scenarios**:

1. **Given** a responder with only `checkpoint-responder`, **When** they request a forensic capture in any namespace, **Then** a Forensic checkpoint is created in the Pod's namespace with a retention deadline (default capture time + 90 days, or the requested value), a forensic hold, and its archive is written to the operator-designated forensic store (the default ClusterCheckpointStore unless the operator designates another), never to a namespace-controlled store.
2. **Given** a Forensic checkpoint under hold, **When** anyone other than a cluster operator tries to delete it, shorten its retention, remove its hold, or change any other spec field, **Then** the request is denied; extending retention is allowed for responders.
3. **Given** a Forensic checkpoint whose retention deadline has passed, **When** the controller next reconciles it, **Then** the hold is removed and the checkpoint can be deleted normally, with its archive deleted from the store.
4. **Given** a user with `edit` or `admin` in a namespace but not `checkpoint-responder`, **When** they try to create a checkpoint with purpose Forensic, **Then** the request is denied with a message naming the missing permission.
5. **Given** the responder role, **When** a responder tries to create a Diagnostic or Migration checkpoint, or to restore, **Then** the role does not permit it: the role grants forensic capture, viewing and download only.

---

### User Story 6 - Opt a workload out of checkpointing entirely (Priority: P2)

The key-management team marks its HSM-proxy Pods (or the whole namespace) with `checkpoint.k8s.io/policy: Never`. No checkpoint of any purpose, requested by anyone — the team, responders, or any controller — captures those Pods.

**Why this priority**: A hard compliance line for Meridian's QSA (G5). Without it, sensitive workloads cannot run in clusters where the feature is enabled.

**Independent Test**: Annotate a Pod with `Never`, then request Diagnostic, Migration and Forensic captures as `edit`, as a responder, and through the Job preemption hook. All must end `Failed`/`PolicyNever` with nothing written.

**Acceptance Scenarios**:

1. **Given** a Pod annotated `checkpoint.k8s.io/policy: Never`, **When** a checkpoint of any purpose (Diagnostic, Migration or Forensic) is requested by any requester, **Then** it ends `Failed` with reason `PolicyNever` and no archive is written to any store or left on the node.
2. **Given** a namespace labeled `checkpoint.k8s.io/policy: Never`, **When** a checkpoint of any Pod in it is requested, **Then** it fails with `PolicyNever`, regardless of the Pod's own annotations.
3. **Given** a Job whose Pod is annotated `Never` on a node that receives a termination notice, **When** the preemption hook runs, **Then** no Migration checkpoint is taken and the Pod is handled as an ordinary preemption.
4. **Given** the policy annotation is added after a checkpoint was created but before capture starts, **When** the capture is about to run on the node, **Then** the policy is re-checked at that moment and the capture fails with `PolicyNever`.

---

### User Story 7 - Move a preempted Job to another node (Priority: P3)

A spot node gets its termination notice. For Jobs that opted in, the Job controller takes a Migration checkpoint of the trainer, the container stops after the upload, the Pod is evicted, and the replacement Pod restores from the checkpoint on another node.

**Why this priority**: High value for Corvid (2,870 GPU-hours/month), but depends on capture, restore and stores, and is bounded by the ~2 minute notice window.

**Independent Test**: Opt a Job in, simulate a termination notice on its node, and confirm the replacement Pod on another node resumes from the captured state.

**Acceptance Scenarios**:

1. **Given** an opted-in Job running on a node that receives a termination notice, **When** the preemption hook runs, **Then** a Migration checkpoint is created in the Job's namespace, the container is stopped only after the archive upload completes, and the replacement Pod references the checkpoint via `restoreFrom` and is scheduled on another node.
2. **Given** the upload does not complete before the node goes away, **When** the replacement Pod is created, **Then** it starts cold (as a normal Job retry) and the checkpoint ends `Failed` with a reason saying the upload did not finish.
3. **Given** a user with `edit`, **When** they run `kubectl checkpoint --migrate` on a Pod in their namespace, **Then** a Migration checkpoint is taken and the container stops after upload.

---

### User Story 8 - Import a checkpoint built elsewhere (Priority: P3)

A research team builds warm checkpoints of a model server in CI with `crictl checkpoint`, pushes them to their own registry, creates a ContainerCheckpoint with an import source pointing at the artifact in their CheckpointStore, and restores it into their inference Deployment.

**Why this priority**: Corvid's main cross-cluster workflow, but an add-on to capture/restore.

**Independent Test**: Push a CRI-produced archive to a team registry, import it through a CheckpointStore in the same namespace, and restore it into a Pod.

**Acceptance Scenarios**:

1. **Given** an archive in the team's registry under its CheckpointStore's repository, **When** a ContainerCheckpoint with an import source referencing that store and artifact (by digest) is created, **Then** the controller reads the artifact manifest, records archive reference, digest, size and summary, and marks it `Completed` without any capture.
2. **Given** an import whose reference points outside the referenced store's endpoint and repository, or (for the default store) outside the importing namespace's own path, **When** it is created, **Then** it is rejected at validation with a message naming the allowed prefix.
3. **Given** an import whose artifact is missing, unreadable with the store's credentials, of the wrong media type, or larger than the configured maximum archive size, **When** the controller processes it, **Then** it ends `Failed` with a reason naming the specific problem.
4. **Given** an imported checkpoint, **When** it is deleted (manually or by TTL), **Then** the external artifact it points to is **not** deleted, because the cluster did not create it.
5. **Given** an imported archive, **When** it is restored, **Then** User Story 3's privilege rules apply exactly as for a locally captured archive.

---

### Edge Cases

- **Checkpoint deleted or expired while a Deployment still references it**: New replicas stay in `ContainerCreating` with `CheckpointNotReady`; existing replicas are unaffected. The TTL controller emits a warning event on the checkpoint before deleting one that is referenced by live Pods or Pod templates in namespaces it can see, and teams can extend the TTL (FR-033).
- **Restore grant revoked after Pods are running**: Running containers are unaffected; new Pods referencing the checkpoint fail with `CheckpointAccessDenied`.
- **Source Pod deleted or node lost mid-capture**: Checkpoint ends `Failed` (`PodGone` / `NodeLost`); any partial upload is cleaned up; the next queued capture for that container (if any) proceeds.
- **Store becomes unready mid-upload**: Checkpoint ends `Failed` with the store's error (URL, status, excerpt) in its message; the node-local file is removed.
- **Archive larger than the maximum archive size (default 64 GiB)**: Capture ends `Failed` with `ArchiveTooLarge` naming the size and the limit; nothing is uploaded.
- **Node disk pressure from the per-node restore cache**: The cache is bounded and evicted least-recently-used, and is subject to normal kubelet disk-pressure eviction; cached archives are readable only by the kubelet and runtime.
- **Two ClusterCheckpointStores marked default**: The second is rejected at validation, naming the existing default.
- **No default store configured and a checkpoint omits storeRef**: Rejected at creation with a message telling the user to name a store or ask the operator to configure a default.
- **Feature gate disabled after objects exist**: Existing objects remain readable; no new captures or restores run; Pods with `restoreFrom` are rejected at creation (field dropped per standard gated-field rules for new objects, preserved on existing ones) and existing restoring Pods that need restart fail with a message naming the disabled gate.
- **Downgrade of a node whose runtime does not support restore**: Restore fails with `RestoreFailed` naming the runtime capability; no cold fallback.
- **Forensic capture of a Pod whose namespace store is broken**: Unaffected, because forensic archives go to the operator's forensic store.
- **Store probe redirect chains**: At most 5 redirects; every hop is checked against the destination rules; credentials are sent only to the store's own host and to a token service named by that host's challenge.
- **Archive integrity**: The kubelet and the download path verify the archive digest against the checkpoint's recorded digest before use; mismatches fail with a message showing both digests.
- **Restoring Pod requires different image**: The restoring container's `image` is still required and supplies the root-filesystem base; if it is not the image recorded in the archive, the kubelet records a `RestoreImageDiffers` event and the runtime decides whether restore can proceed (failures surface as `RestoreFailed`).

## Requirements *(mandatory)*

### Functional Requirements

#### Enablement

- **FR-001**: All new API types, the `restoreFrom` field, the checkpoint controller and kubelet capture/restore behaviour MUST be inactive unless the `ContainerCheckpointAPI` feature gate (alpha, default off) is enabled on the relevant component, and MUST additionally require the existing `ContainerCheckpoint` gate.
- **FR-002**: The existing node-local checkpoint endpoint and its `nodes/checkpoint` authorization MUST remain unchanged.

#### Capture

- **FR-003**: Users MUST be able to request a checkpoint of a named container (regular, init or ephemeral) of a named Pod in the checkpoint's own namespace. The Pod MUST be Running; otherwise the checkpoint fails with a specific reason.
- **FR-004**: The system MUST capture the container on the node running the Pod, upload the archive to the selected store (the referenced namespace store, else the default cluster store), record node, capture time, archive reference (by digest), digest, size and a summary (image, runtime, process count), and remove the node-local copy afterwards.
- **FR-005**: The checkpoint MUST progress through the phases `Pending`, `Capturing`, `Uploading`, then `Completed` or `Failed`, with conditions and events (`Captured`, `Uploaded`, `CaptureFailed`) explaining each transition and failure.
- **FR-006**: Capture MUST leave the container running by default. Migration captures MUST stop the container only after the archive upload completes.
- **FR-007**: At most one capture per container MUST be in progress at a time; further requests wait in `Pending`.
- **FR-008**: Captures MUST fail with `ArchiveTooLarge` when the archive exceeds the configured maximum (default 64 GiB).

#### Opt-out policy

- **FR-009**: A Pod annotated `checkpoint.k8s.io/policy: Never`, or any Pod in a namespace labeled `checkpoint.k8s.io/policy: Never`, MUST NOT be captured for any purpose (Diagnostic, Migration or Forensic) by any requester, including workload controllers and responders. The request MUST end `Failed` with reason `PolicyNever` and nothing written to the node or any store.
- **FR-010**: The policy MUST be evaluated on the node immediately before capture, using the current Pod and namespace, not only when the request is created.

#### Import

- **FR-011**: Users MUST be able to register an existing archive (produced by any CRI runtime that supports checkpointing, e.g. containerd ≥ 2.0 or CRI-O ≥ 1.25, from any cluster or CI) as a checkpoint without capturing anything; the system reads the artifact's manifest, records archive details and summary, and marks it `Completed`, emitting an `Imported` event.
- **FR-012**: An import MUST reference a store the checkpoint may use (a CheckpointStore in its own namespace, or the default store), and its artifact reference MUST be by digest and lie within that store's endpoint and repository — for the default store, within the importing namespace's own path (`<endpoint>/<namespace>/…`). Other references MUST be rejected at validation.
- **FR-013**: The system MUST reject imports whose artifact has the wrong media type, exceeds the maximum archive size, or cannot be read with the store's credentials, with a reason naming the problem.

#### Stores

- **FR-014**: Namespace admins MUST be able to create CheckpointStores in their namespace (HTTPS endpoint, repository, credentials Secret of type `kubernetes.io/dockerconfigjson` in the same namespace, optional CA bundle). A checkpoint MAY reference only a CheckpointStore in its own namespace, or the default ClusterCheckpointStore.
- **FR-015**: Cluster operators MUST be able to create ClusterCheckpointStores; at most one MAY be marked default. Archives in the default store MUST be written under `<endpoint>/<namespace>/<checkpoint-name>`, and each tenant's access to the default store through this feature MUST be confined to its own namespace's path.
- **FR-016**: The system MUST probe every store on creation and every probe interval thereafter (default 60 s): reach the registry API root, follow the standard registry bearer-token flow when challenged, and verify push access to the repository. Each request MUST time out after 10 s.
- **FR-017**: Store probes, archive pushes and pulls performed from control-plane components MUST refuse to connect to loopback, link-local (including cloud metadata), unspecified and multicast addresses, and to any additional ranges the operator configures as blocked (e.g., the cluster's Pod/Service CIDRs and control-plane hosts). The check MUST apply after DNS resolution and on every redirect hop and token-service URL, and MUST allow at most 5 redirects. Operators MAY allow-list specific ranges for in-cluster registries.
- **FR-018**: Store credentials MUST only be sent to the store's own host, the hosts it redirects to for the same request, and the token service named in that host's authentication challenge.
- **FR-019**: The store's `Ready` condition MUST report the probe result with a specific reason (`AuthFailed`, `TLSFailed`, `Unreachable`, `DestinationNotAllowed`, `PushDenied`, `InvalidCredentialsSecret`, …) and, on failure, a message containing the failing URL (with any credentials or query-string tokens redacted), the HTTP status, and at most the first 1 KiB of the response body with non-printable characters removed, plus the time of the probe.
- **FR-020**: Pushes and pulls to a namespace store MUST use that store's credentials. Pushes and pulls to the default store by nodes MUST use the operator-configured node credential for that registry; tenants never see or supply default-store credentials.

#### Restore

- **FR-021**: Pod containers (directly and in Pod templates of Deployments, ReplicaSets, StatefulSets, Jobs, etc.) MUST support an optional `restoreFrom` reference to a checkpoint by name and optional namespace (defaulting to the Pod's namespace). The container still requires `image`, used as the root-filesystem base.
- **FR-022**: A container with `restoreFrom` MUST start from the referenced checkpoint's archive instead of the image entrypoint, and record a `Restored` event. If the checkpoint does not exist or is not `Completed`, the container MUST wait in `ContainerCreating` with reason `CheckpointNotReady`.
- **FR-023**: Restoring from a checkpoint in **another** namespace MUST require an explicit restore grant created in the checkpoint's (source) namespace that names the target namespace and either a specific checkpoint or all checkpoints in the source namespace. Creating grants MUST require `admin` in the source namespace. Without a matching grant, the Pod MUST be rejected at creation where the request can be checked, and otherwise MUST stay in `ContainerCreating` with reason `CheckpointAccessDenied` and an event naming the missing grant. Same-namespace restore requires only permission to create the Pod.
- **FR-024**: Nodes MUST only be able to read a checkpoint (and the store and credentials needed to fetch its archive) when it is assigned to them for capture or is referenced by a Pod bound to them whose reference is permitted under FR-023.
- **FR-025**: The kubelet MUST verify the fetched archive's digest against the checkpoint's recorded digest before restoring, and MAY cache archives per node by digest within a bounded, evictable cache readable only by the kubelet and runtime.
- **FR-026**: A restored container MUST run with the security context the restoring Pod was admitted with (user, groups, capabilities, privileged flag, seccomp, AppArmor/SELinux, host namespaces). The archive's recorded runtime settings MUST be treated as untrusted. If the archive requires any setting broader than the admitted Pod allows, restore MUST fail with reason `RestoreSettingsExceedPod` and an event listing each differing dimension; it MUST NOT proceed with the archive's settings.
- **FR-027**: Mounts in a restored container MUST come only from the restoring Pod's declared volumes; no host path or mount source MUST be taken from the archive. A recorded mount with no matching Pod volume MUST fail the restore with `RestoreSettingsExceedPod`.
- **FR-028**: Environment variables, volumes and the ServiceAccount token MUST be provided from the restoring Pod's spec.
- **FR-029**: If restore fails for any reason, the container MUST fail with reason `RestoreFailed` (or the more specific reasons above) and a message describing the cause; the kubelet MUST NOT fall back to a cold start.

#### Forensics & retention

- **FR-030**: Creating a Forensic checkpoint MUST require a dedicated permission (granted by `checkpoint-responder`, not by `view`, `edit` or `admin`). Forensic checkpoints MUST live in the namespace of the Pod they capture and MUST be written to the operator-designated forensic store (default: the default ClusterCheckpointStore); a namespace store MUST NOT be accepted for Forensic purpose.
- **FR-031**: A Forensic checkpoint MUST carry a retention deadline (default capture time + 90 days, overridable at creation) and a forensic hold that blocks deletion until the deadline has passed. Only the checkpoint controller (after the deadline) or a cluster operator MAY remove the hold. Its retention deadline MAY only be extended, and only by holders of the forensic permission or cluster operators; no other field of a Forensic checkpoint's spec may change.
- **FR-032**: A Forensic checkpoint's archive MUST be referenced by digest and MUST NOT be deletable or overwritable through any path in this feature before the hold is released.
- **FR-033**: Non-forensic checkpoints MUST be deleted automatically `ttlSecondsAfterCompletion` after completion (default 7 days, operator-configurable). The TTL MAY be changed after creation by users who can update the checkpoint.
- **FR-034**: A checkpoint's spec MUST be immutable after creation except for the TTL (non-forensic) and the retention deadline (forensic, extend-only per FR-031).
- **FR-035**: Deleting a checkpoint whose archive was written by this cluster MUST delete that archive from its store and emit `ArchiveDeleted`. Deleting an imported checkpoint MUST NOT delete the external artifact.

#### Download

- **FR-036**: Authorized users MUST be able to download a `Completed` checkpoint's archive through the Kubernetes API, streamed from the store using the same credentials the nodes would use, subject to FR-017.
- **FR-037**: The command-line client MUST provide capture (`kubectl checkpoint`, with `--forensic`, `--retain`, `--migrate`) and download (`kubectl checkpoint download <name> -o <file>`); download MUST verify the digest and report a mismatch as an error naming both digests.

#### Access control

- **FR-038**: Default role aggregation MUST be:

  | Role | Checkpoints | Archive download | Namespace stores | Restore grants |
  |------|-------------|------------------|------------------|----------------|
  | `view` | get, list, watch | — | get, list, watch | get, list, watch |
  | `edit` | all verbs (excluding Forensic purpose) | get | get, list, watch | get, list, watch |
  | `admin` | all verbs (excluding Forensic purpose) | get | all verbs | all verbs |

- **FR-039**: A new ClusterRole `checkpoint-responder` MUST grant, in all namespaces: creating Forensic checkpoints; get, list, watch on checkpoints; extending the retention of Forensic checkpoints; archive download; and get on Pods. It MUST NOT grant Diagnostic/Migration capture, restore grants, store management, or any node permission.
- **FR-040**: ClusterCheckpointStores MUST be writable only by cluster operators.
- **FR-041**: Status of checkpoints MUST be writable only by the checkpoint controller and by the node the checkpoint is assigned to.
- **FR-042**: Using this feature MUST NOT require SSH, privileged workloads, or `nodes/checkpoint` for any persona.

#### Observability

- **FR-043**: The system MUST expose counts and durations for captures (by purpose and result), restores (by result), archive sizes, and store probes (by result).
- **FR-044**: The system MUST record events on checkpoints (`Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`) and on restoring Pods (`Restored`, `RestoreFailed`, `RestoreSettingsExceedPod`, `CheckpointAccessDenied`, `RestoreImageDiffers`).
- **FR-045**: Creation, update and deletion of all new objects, and every archive download, MUST appear in the API audit log like any other request.

### Key Entities

- **ContainerCheckpoint** (namespaced): One captured or imported container state. Source (exactly one of: Pod + container in the same namespace, or import of an existing artifact), optional store reference, purpose (Diagnostic / Migration / Forensic), TTL or retention deadline. Status: phase, node, capture time, archive (reference by digest, digest, size), summary (image, runtime, process count), conditions.
- **Checkpoint archive**: The runtime's checkpoint output stored as a single OCI artifact (`application/vnd.k8s.checkpoint.v1.tar`): process memory, registers, file descriptors, sockets, root-filesystem diff, the recorded runtime configuration, and the container log. Classified as secret-equivalent data.
- **CheckpointStore** (namespaced): A team-owned registry location: HTTPS endpoint, repository, credentials Secret in the same namespace, optional CA bundle. Status: `Ready` condition with reason, message and probe time.
- **ClusterCheckpointStore** (cluster-scoped): Operator-owned store with the same fields plus a `default` marker (at most one) and an optional forensic designation. Default-store archives are partitioned per namespace.
- **Restore grant** (namespaced, in the source namespace): Permission for a named target namespace to restore from one or all checkpoints in the source namespace. Modelled on Gateway API's ReferenceGrant.
- **restoreFrom** (Pod container field): Reference to a checkpoint by name and optional namespace.
- **Checkpoint policy**: `checkpoint.k8s.io/policy: Never` on a Pod (annotation) or namespace (label).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace developer with no node access captures a running container and has the archive downloaded and digest-verified on their workstation with no involvement from a cluster administrator; for a 1 GiB container, capture-to-`Completed` takes under 2 minutes on a store with ≥ 100 MB/s throughput.
- **SC-002**: Median time from a security alert to a preserved forensic capture drops from 52 minutes to under 5 minutes for design partner Meridian.
- **SC-003**: Restored match servers at design partner Talon reach ready in under 30 seconds at p50 (vs. 7m40s cold), with 40 replicas restored from one checkpoint.
- **SC-004**: At design partner Corvid, at least 50% of the GPU-hours currently lost to spot reclaims on opted-in Jobs are recovered by restore-on-another-node.
- **SC-005**: A misconfigured store shows the correct `Ready=False` reason and an actionable message within 60 seconds of creation in 100% of tested failure modes (wrong password, SSO login page, proxy error, bad CA, unreachable host, blocked destination); at Larkspur, registry-connectivity/auth tickets for this feature are at least 30% lower than the 38% baseline share.
- **SC-006**: 0 Pods annotated or namespaced with `policy: Never` are captured in conformance tests across all purposes and requesters.
- **SC-007**: 0 restored containers run with any privilege, identity, profile or mount beyond what their admitted Pod spec allows, verified by tests that restore deliberately over-privileged archives under each Pod Security level.
- **SC-008**: 0 cross-namespace restores succeed without a matching grant, and 0 archive downloads succeed for `view`-only users.
- **SC-009**: 0 Forensic checkpoints or archives are deleted, shortened or altered before their retention deadline by any non-operator identity, including the namespace's own `admin`.
- **SC-010**: 0 store probes, pushes, pulls or downloads from control-plane components reach a blocked address range, verified against loopback, link-local metadata, and operator-blocked CIDRs including through redirects and token-service URLs.
- **SC-011**: 0 multi-GB archives written by the cluster remain in stores after their checkpoint is deleted (no orphans), and 0 imported external artifacts are deleted by the cluster.

## Assumptions

### Decisions that deviate from the PRD (made because no reviewer was available; each should be confirmed in KEP review)

- **D1 — Opt-out applies to Migration too (PRD FR-5 vs. G5).** PRD FR-5 exempts Migration checkpoints from `policy: Never`, which contradicts G5 ("never captured … not by any controller") and Meridian's hard line, and would let any `edit` user bypass the opt-out with `kubectl checkpoint --migrate`. Decision: the policy applies to every purpose and requester (FR-009). A namespace-level label is added because Pod annotations are editable by every `edit` user, whereas namespace labels are not.
- **D2 — Restored containers are bounded by the admitted Pod spec (PRD FR-16).** PRD FR-16 runs the restored process with the archive's recorded identity, capabilities, profiles and mounts and treats the Pod's `securityContext` as informational. Since archives can be imported from anywhere (FR-8) and admission evaluates only the Pod as submitted (§7.3), this would let anyone who can create a Pod run a privileged container with host mounts, bypassing Pod Security Admission. Decision: the admitted Pod spec is authoritative; restore fails (`RestoreSettingsExceedPod`) rather than widening privileges (FR-026, FR-027). This narrows G4 "faithful restore" to "faithful within the Pod's admitted privileges"; teams restore into a Pod whose security context matches the source.
- **D3 — Cross-namespace restore requires an explicit grant (PRD FR-14).** PRD FR-14 lets anyone who can create a Pod in any namespace restore any checkpoint from any other namespace. Checkpoints contain process memory (credentials, keys, customer data), so this would expose every namespace's secrets to every namespace. Decision: an explicit restore grant in the source namespace, created by its `admin`, is required (FR-023). A grant on the namespace pair (not a check against the Pod creator) keeps controller-created Pods working, which was PRD FR-14's concern.
- **D4 — Archive download is not in `view` (PRD §8).** The PRD aggregates archive download into `view` by analogy with `pods/log`. An archive is a full memory dump and is closer to a Secret than to a log; `view` deliberately does not include Secrets. Decision: download is in `edit` and `admin` (who can already read Secrets and exec into Pods), and in `checkpoint-responder` (FR-038).
- **D5 — Forensic evidence is protected from the namespace it was taken from (PRD FR-20, FR-23, §8).** As written, `edit` has all verbs on checkpoints, so the team under investigation could remove the hold, shorten `retainUntil`, delete the object, or choose a namespace store it controls and delete the artifact in its own registry — defeating G6. Decision: Forensic purpose requires a dedicated permission; Forensic archives go to an operator-designated store; the hold is removable only by the controller after the deadline or a cluster operator; retention is extend-only (FR-030–FR-032). `checkpoint-responder` is limited to forensic capture, view, retention extension and download — its PRD `update` verb is narrowed accordingly.
- **D6 — Control-plane egress restrictions on store access (PRD FR-11, FR-12, FR-24, §7.4).** The probe runs in kube-controller-manager against tenant-supplied URLs, follows redirects and attacker-supplied token `realm` URLs, and echoes response bodies into status; the download path does the same from kube-apiserver. Unrestricted, that is a server-side request forgery with response read-back into the control-plane network (cloud metadata, internal services). Decision: HTTPS only, blocked address ranges checked after DNS resolution on every hop, bounded redirects, credentials only to the store's host and its announced token service, redacted URLs, sanitized 1 KiB excerpts (FR-017–FR-019). Larkspur's self-service diagnostics are preserved for real registries.
- **D7 — Import confinement (PRD FR-7, FR-8).** Unrestricted import references would let a tenant import (and then download or restore) another namespace's archive from the shared default store using the operator's credentials. Decision: imports are confined to the referenced store's repository and, for the default store, the importing namespace's path, and must be by digest (FR-012).
- **D8 — Deleting an import does not delete the artifact (PRD FR-22).** PRD FR-22 would delete externally owned artifacts (CI output, another cluster's archives). Decision: only archives the cluster wrote are deleted on checkpoint deletion (FR-035).

### Other assumptions

- Open question 1 (resumable download for 50+ GiB): out of scope for Alpha; digest-verified streaming download is provided, and standard OCI tools remain usable against team stores.
- Open question 2 (preemption hook default): opt-in per Job for Alpha, to avoid surprising disruption and storage cost.
- Open question 3 (`--tcp-established`): TCP connection repair is out of scope for Alpha; restored processes see established connections as broken and must reconnect.
- Open question 4 (naming): the PRD names `ContainerCheckpoint`, `CheckpointStore` and `ClusterCheckpointStore` are used; API review may rename.
- Restore grant naming and shape are left to API review; the behaviour in FR-023 is what is required.
- Only containerd ≥ 2.0 and CRI-O ≥ 1.25 with CRIU are supported runtimes; nodes without restore support fail restores with `RestoreFailed`.
- Volume contents, live migration, cross-cluster store federation, at-rest encryption of archives, and GPU device memory beyond runtime/CRIU plugin support are out of scope (PRD N1–N5). Because archives are not encrypted by the cluster, operators and teams are responsible for registry access control and encryption at rest.
- Controller defaults are operator-configurable: probe interval 60 s, TTL 7 days, forensic retention 90 days, maximum archive size 64 GiB, blocked/allowed egress ranges, forensic store designation.
- The kubelet credential-provider mechanism already used for private image registries supplies node credentials for the default store; the API server uses an operator-supplied pull credential for downloads from it.
- Delivery follows the PRD milestones: capture + default store + download (2027-01-26); restore, import, namespace stores (2027-02-23); forensics, retention, kubectl (2027-03-09); v1.39 Alpha (2027-04-21). The security decisions D1–D8 land with the milestone of the capability they constrain, not after it.

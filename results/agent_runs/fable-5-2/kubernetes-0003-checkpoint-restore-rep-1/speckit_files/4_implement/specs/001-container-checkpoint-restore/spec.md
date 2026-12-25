# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access. Alpha in v1.39 behind feature gate `ContainerCheckpointAPI`."

## Overview

Container checkpointing exists today only as a node-local endpoint that cluster administrators alone can call, that leaves a file on the node, and that has no supported restore path. This feature exposes capture, storage, restore, import, download and retention of container checkpoints as namespaced cluster API objects, so that namespace users, security responders and workload controllers can use them without node access.

A checkpoint archive contains the full memory of the captured processes. It therefore contains whatever secrets, keys and tokens those processes held, and restoring it runs whatever the archive contains. This specification treats **reading an archive as equivalent to reading the workload's secrets** and **restoring an archive as equivalent to running untrusted code**, and sets access rules accordingly. Where that reading conflicts with a detail of the PRD, the conflict and the decision taken are listed under [Decisions that depart from the PRD](#decisions-that-depart-from-the-prd).

Names of API kinds, fields, roles, reasons and commands appear in this document because they are the user-facing surface of the feature; how they are implemented is left to planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture and download a checkpoint without node access (Priority: P1)

A namespace developer wants a snapshot of a running container to debug it. They create a `ContainerCheckpoint` naming a Pod and container in their namespace (directly or with `kubectl checkpoint`). The container keeps running. When the checkpoint reports `Completed`, they download the archive through the cluster API and the tool confirms it is intact.

**Why this priority**: Everything else (restore, forensics, migration) depends on a capture that works through the API. On its own it already removes the need for node access to obtain a checkpoint.

**Independent Test**: With the feature enabled and a default store configured, a user holding only the namespace `edit` role checkpoints a running container and downloads the archive, with no node access and no `nodes/checkpoint` permission.

**Acceptance Scenarios**:

1. **Given** a running Pod and a user with `edit` in its namespace, **When** the user creates a `ContainerCheckpoint` for one of its containers with no store named, **Then** the checkpoint progresses to `Completed`, records the node, capture time, archive reference, digest, size and a summary, the container is still running, and no archive file is left on the node.
2. **Given** a `Completed` checkpoint, **When** a user with `edit` runs `kubectl checkpoint download <name> -o file.tar`, **Then** the archive is written locally and the command fails loudly if its digest does not match the recorded digest.
3. **Given** a user with only `view` in the namespace, **When** they list checkpoints, **Then** they see the objects and their status; **When** they request the archive, **Then** the request is denied.
4. **Given** a Pod that is not running, or a container name the Pod does not have, **When** a checkpoint is requested, **Then** it ends `Failed` with a reason naming the specific problem and nothing is stored.
5. **Given** a capture already in progress for a container, **When** a second checkpoint of the same container is requested, **Then** the second waits in `Pending` until the first finishes.
6. **Given** a user with no permissions in namespace B, **When** they create a checkpoint in namespace A naming a Pod in namespace B, **Then** it is not possible: a checkpoint can only capture a Pod in its own namespace.

---

### User Story 2 - Opted-out workloads are never captured (Priority: P1)

The key-management team marks its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. From then on no checkpoint of those Pods succeeds — not from the team itself, not from a security responder, not from a workload controller, not for any purpose.

**Why this priority**: It is a hard compliance line for a design partner and a stated goal (G5). Shipping capture without it would make the feature unusable in regulated clusters.

**Independent Test**: Annotate a Pod, then attempt Diagnostic, Forensic and Migration captures as a namespace admin, as a responder, and through the Job migration path; every attempt fails with `PolicyNever` and no archive exists anywhere.

**Acceptance Scenarios**:

1. **Given** a Pod carrying the opt-out, **When** any identity requests a checkpoint with any purpose, **Then** the checkpoint ends `Failed` with reason `PolicyNever`, the container is not paused or stopped, and nothing is written to the node or to any store.
2. **Given** an opted-out Pod owned by a Job with migration enabled, **When** its node is reclaimed, **Then** no checkpoint is taken and the Job follows its ordinary failure handling.
3. **Given** a capture waiting in `Pending`, **When** the opt-out is added to the Pod before the capture starts, **Then** the capture fails with `PolicyNever`.

---

### User Story 3 - Restore a warm checkpoint into new Pods, including across namespaces (Priority: P2)

A developer warms a match server in `match-staging` and checkpoints it. The staging team lead shares that checkpoint with `match-prod`. The release pipeline sets `restoreFrom` on the `match-prod` Deployment's Pod template; each new replica resumes from the warm state instead of starting cold.

**Why this priority**: Restore is the main reason three of the four design partners want the feature, but it depends on capture and carries the largest security surface.

**Independent Test**: Checkpoint a container, create a Deployment whose template restores from it, and confirm every replica resumes the captured process state; repeat from a second namespace with and without a sharing grant.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the Pod's own namespace and a Pod spec whose security settings match those recorded at capture, **When** the Pod is created with `restoreFrom`, **Then** the container resumes from the captured state rather than the image's entrypoint and a `Restored` event is recorded.
2. **Given** a checkpoint in `match-staging` that its namespace admin has shared with `match-prod`, **When** a Deployment in `match-prod` restores from it, **Then** all replicas restore successfully.
3. **Given** a checkpoint in another namespace that has **not** been shared with the Pod's namespace, **When** a Pod references it, **Then** the container does not start, no archive data reaches the Pod, and the reported reason is the same as for a checkpoint that does not exist.
4. **Given** a referenced checkpoint that is not yet `Completed`, **When** the Pod is scheduled, **Then** it waits in `ContainerCreating` with reason `CheckpointNotReady` and starts once the checkpoint completes.
5. **Given** an archive whose recorded settings (user, groups, capabilities, privileged flag, seccomp/AppArmor profile, mounts) differ from what the restoring Pod's spec declares, **When** restore is attempted, **Then** the container fails with `RestoreFailed` naming the differing settings, and nothing runs with the archive's settings.
6. **Given** a restore that fails for any reason, **When** the container is retried, **Then** it never silently falls back to a cold start.
7. **Given** a namespace enforcing the `restricted` Pod Security level, **When** a Pod restores from an archive captured from (or crafted to describe) a privileged container, **Then** no privileged container results.

---

### User Story 4 - Bring your own registry and see why it does not work (Priority: P2)

A team lead creates a `CheckpointStore` pointing at the team's registry project. Within a minute the store shows whether it is usable. If not, the status says which URL failed, with what response, and what kind of failure it is, so the team can fix it without a support ticket.

**Why this priority**: Team-owned storage is required by two partners for cost reasons and is a prerequisite for import, but the default store is enough for a first working feature.

**Independent Test**: Create stores with a wrong password, an unreachable host, an untrusted certificate and a correct configuration; each shows a distinct, accurate status within a minute, and fixing the configuration turns it `Ready`.

**Acceptance Scenarios**:

1. **Given** a store with correct endpoint, repository and credentials, **When** it is created, **Then** it reports `Ready=True` within 60 seconds and checkpoints naming it are stored there.
2. **Given** a store with bad credentials, **When** it is checked, **Then** it reports `Ready=False`, reason `AuthFailed`, with the failing URL, the HTTP status and the registry's own error text.
3. **Given** a store whose endpoint answers with something that is not a registry (login page, proxy error page), **When** it is checked, **Then** the status says so and identifies the kind of response, without reproducing the page content.
4. **Given** a store whose endpoint, a redirect from it, or its token service resolves to a loopback, link-local, cloud-metadata or control-plane address, **When** it is checked, **Then** no request is sent to that address and the store reports `Ready=False` with a reason stating the destination is not permitted.
5. **Given** a failing store that is then fixed, **When** the next check runs, **Then** it turns `Ready=True` with no other action.
6. **Given** a checkpoint naming a store that is not `Ready`, **When** capture is requested, **Then** the checkpoint fails or waits with a reason pointing at the store, before the container is paused.

---

### User Story 5 - Forensic capture with a retention hold (Priority: P3)

An alert fires on a payments Pod. A security responder, who is neither a cluster administrator nor has node access, runs `kubectl checkpoint <pod> -c <container> -n payments --forensic --retain 400d`. The capture is preserved unchanged for 400 days regardless of what namespace users do, and the security team downloads it for analysis.

**Why this priority**: High value for one partner and builds entirely on Story 1; the additional work is the hold and its protection.

**Independent Test**: As a responder, take a forensic capture; then, as a namespace admin, try to delete it, shorten its hold, strip its hold marker, and alter or delete the stored archive; all attempts fail until the hold expires.

**Acceptance Scenarios**:

1. **Given** a user bound to `checkpoint-responder`, **When** they create a forensic checkpoint of a Pod in any namespace, **Then** it completes with a hold until the requested date (90 days after capture if none is given) and the responder can download it.
2. **Given** a forensic checkpoint under hold, **When** a namespace user with `edit` or `admin` tries to delete it, shorten or clear `retainUntil`, or remove the hold, **Then** the request is rejected, and the object and archive remain.
3. **Given** a forensic checkpoint under hold, **When** a responder extends `retainUntil`, **Then** the new date applies.
4. **Given** a forensic checkpoint whose hold has passed, **When** an authorized user deletes it, **Then** it and its archive are removed normally.
5. **Given** a user without the forensic permission, **When** they create a checkpoint with `purpose: Forensic`, **Then** the request is rejected.
6. **Given** a responder, **When** they request a `Migration` capture, **Then** the request is rejected: the responder role does not permit stopping workloads.

---

### User Story 6 - Import a checkpoint produced elsewhere (Priority: P3)

A research team builds warm checkpoints in CI and pushes them to its own registry. They register one in the cluster by creating a `ContainerCheckpoint` that points at the artifact in their `CheckpointStore`, then restore from it like any other checkpoint.

**Why this priority**: Enables the cross-cluster and CI workflows; depends on namespace stores and restore.

**Independent Test**: Push an archive made outside the cluster to a team registry, import it by digest, and restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** an archive in the team's own `Ready` store, **When** a checkpoint is created that imports it by digest, **Then** it becomes `Completed` with archive details and summary filled in, is marked as imported, and no capture occurs.
2. **Given** an import whose reference lies outside the named store's endpoint and repository, names no digest, or names no namespace store, **When** it is created, **Then** it is rejected with a message stating which rule was broken.
3. **Given** an imported checkpoint, **When** it is deleted, **Then** the object is removed and the artifact in the team's registry is left untouched.
4. **Given** an imported archive that describes a more privileged container than the restoring Pod declares, **When** restore is attempted, **Then** it fails as in Story 3, scenario 5.
5. **Given** an imported artifact that is not a checkpoint archive or exceeds the maximum archive size, **When** it is imported, **Then** the checkpoint ends `Failed` with a specific reason.

---

### User Story 7 - Move a preempted Job to another node (Priority: P3)

A training Job has opted in to migration. Its node receives a reclaim notice. The Job controller captures the trainer with a `Migration` checkpoint, the Pod is evicted, and the replacement Pod resumes from the checkpoint on another node instead of restarting the run.

**Why this priority**: Large measured saving for one partner, but it is the last piece: it needs capture, stores and restore all working, plus controller integration.

**Independent Test**: Run an opted-in Job, trigger a node reclaim, and confirm the replacement Pod continues from the captured progress on a different node.

**Acceptance Scenarios**:

1. **Given** an opted-in Job with a running Pod, **When** its node is reclaimed, **Then** a `Migration` checkpoint is uploaded, the source container is stopped only after the upload succeeds, and the replacement Pod restores from it.
2. **Given** a Job that has not opted in, **When** its node is reclaimed, **Then** behavior is unchanged from today.
3. **Given** a migration capture that cannot complete before the node goes away, **When** the Pod is lost, **Then** the Job replaces it with an ordinary cold start under its usual failure policy.
4. **Given** a user who may create checkpoints but may not delete the target Pod, **When** they request a `Migration` capture (for example with `kubectl checkpoint --migrate`), **Then** the request is rejected.

---

### Edge Cases

- **Pod disappears mid-capture or while a request is `Pending`**: the checkpoint ends `Failed` with a specific reason; partial files on the node and partial uploads are removed.
- **Node disk is low**: capture is refused or aborted with a specific reason before it can push the node into disk pressure; other workloads on the node are not evicted because of a checkpoint.
- **Archive larger than the configured maximum** (default 64 GiB): capture, import and download each fail with a reason stating the limit.
- **Archive in the store no longer matches the recorded digest**: restore and download fail; the content is never used.
- **Checkpoint deleted or expired while a workload template still references it**: new replicas wait or fail with a clear reason and are not cold-started. The default 7-day lifetime makes this likely for long-lived Deployments; users are expected to extend the lifetime of checkpoints they deploy from.
- **Sharing grant withdrawn**: Pods already restored keep running; new restores from the other namespace stop working.
- **Archive cached on a node**: a Pod that is not entitled to a checkpoint cannot restore from it merely because another Pod's restore left it on the node.
- **Store or its credentials removed while checkpoints still use it**: archive cleanup is retried and the checkpoint stays visibly pending deletion with the reason; a store cannot be removed while checkpoints that were captured into it remain.
- **Namespace deleted while it holds a forensic checkpoint under hold**: the hold wins; namespace removal does not complete until the hold is released by expiry or by a cluster operator.
- **Two `ClusterCheckpointStore` objects marked default**: the second is rejected.
- **No default store configured**: a checkpoint that names no store fails with a reason saying so.
- **Pod with `restoreFrom` lands on a node that cannot restore** (feature disabled there, older node, runtime without restore support): the container fails with `RestoreFailed`; it must not start cold because the node did not understand the request.
- **Opt-out removed by someone who may edit the Pod**: the Pod becomes capturable again. The opt-out protects a workload from everyone who cannot change that Pod; see Assumptions.
- **Feature disabled after use**: existing checkpoints and archives are not destroyed; Pods already restored keep running; no new captures or restores happen.
- **Restored process and the new Pod's environment**: the resumed processes keep the memory they were captured with, including environment values and credentials from the source Pod. The restoring Pod's volumes and ServiceAccount token are supplied fresh; its environment variables apply only to processes started after the restore.

## Requirements *(mandatory)*

PRD requirement numbers are given in parentheses for traceability.

### Functional Requirements

**Capture**

- **FR-001** (PRD FR-1, G1, G7): Users MUST be able to request a checkpoint of a named container in a named, running Pod by creating a `ContainerCheckpoint` in that Pod's namespace, without node access and without the `nodes/checkpoint` permission. The container may be a regular, init or ephemeral container. A checkpoint MUST NOT be able to target a Pod in another namespace.
- **FR-002** (PRD FR-2): The system MUST carry out the capture on the node running the Pod, store the archive in the store the checkpoint names (the cluster default store when none is named), and report progress through the phases `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`, together with node, capture time, archive reference, digest, size, a summary (image, runtime, process count) and conditions.
- **FR-003** (PRD FR-3): `Diagnostic` and `Forensic` captures MUST leave the container running. `Migration` captures MUST stop the container, and only after the archive has been stored successfully.
- **FR-004** (PRD FR-4, G5; overrides PRD FR-5): A Pod carrying `checkpoint.k8s.io/policy: Never` MUST NOT be captured by anyone, for any purpose, including `Migration`. The check MUST happen before the container is paused; the checkpoint ends `Failed` with reason `PolicyNever` and nothing is written anywhere.
- **FR-005** (PRD FR-5): `Migration` captures MUST be creatable by workload controllers and by `kubectl checkpoint --migrate`. Because they stop the workload, the requester MUST also be permitted to delete the target Pod.
- **FR-006** (PRD FR-6): At most one capture per container MAY be in progress; further requests wait in `Pending` and are resolved (run or failed with a reason) when the capture ahead of them ends or the Pod goes away.
- **FR-007**: Captures MUST be bounded so that one namespace cannot exhaust shared resources: the archive size limit applies, node disk space is checked, the local file is removed after upload or failure, and cluster operators MUST be able to cap the number of checkpoints per namespace with the cluster's usual quota mechanism.
- **FR-008**: Only the system components that perform the work MUST be able to write a checkpoint's status. A node MUST be able to read and update only the checkpoints assigned to it and read those its own Pods restore from, and MUST be able to obtain store credentials only for those same checkpoints.

**Import**

- **FR-009** (PRD FR-7, FR-8): Users MUST be able to register an existing archive as a `ContainerCheckpoint` without a capture. Archives produced outside the cluster by any compatible container runtime are accepted. The checkpoint's status MUST show that it was imported.
- **FR-010**: An import MUST name a `CheckpointStore` in the checkpoint's own namespace, MUST reference the artifact by digest, and the reference MUST lie within that store's endpoint and repository. Imports from the cluster default store are not supported.
- **FR-011**: Archives MUST be treated as untrusted input wherever they are read (import, restore, download): size-limited, structurally validated, and never able to write outside the place they are unpacked.

**Stores**

- **FR-012** (PRD FR-9): Namespace admins MUST be able to define `CheckpointStore` objects (endpoint, repository, credentials reference, optional CA bundle) in their namespace. Cluster operators MUST be able to define `ClusterCheckpointStore` objects, at most one of which is the default. A checkpoint may name a store in its own namespace or use the default.
- **FR-013** (PRD FR-10, §7.5): Namespace-store operations MUST use the credentials the store references, which MUST be a registry-credential Secret in the store's namespace. Default-store operations MUST use operator-supplied credentials that tenants never see. Default-store archives are kept under a per-namespace path.
- **FR-014** (PRD FR-11): The system MUST check each store when it is created or changed and at a regular interval (default 60 seconds), verifying that it is reachable, that authentication succeeds, and that the repository accepts pushes.
- **FR-015** (PRD FR-12, modified): Each store MUST report a `Ready` condition with the time of the last check. On failure the message MUST include the URL that failed, the HTTP status (or the network/TLS error), and a classification of the cause. When the response is a standard registry or token-service error, its error text MUST be included, truncated to 1 KiB. Responses that are not in that form MUST be described (for example "HTML page, likely a login or proxy page") and MUST NOT be reproduced.
- **FR-016**: Every connection the system makes to a store on a user's behalf (checks, pushes, pulls, imports, downloads, deletions) MUST refuse loopback, link-local, cloud-metadata and control-plane destinations, MUST apply the same rule to redirects and token-service addresses and to what names actually resolve to at connection time, and MUST require encrypted transport. Cluster operators MUST be able to further restrict permitted destinations. Store credentials MUST only be sent to the store's own endpoint and the token service it designates.

**Restore**

- **FR-017** (PRD FR-13, §4.3): A container MUST be able to declare `restoreFrom` a checkpoint, in Pods and in the Pod templates of workload controllers. Such a container resumes from the archive instead of the image entrypoint. While the checkpoint is not `Completed` the Pod waits in `ContainerCreating` with reason `CheckpointNotReady`.
- **FR-018** (PRD FR-14, G2, modified): A Pod MAY restore from a checkpoint in another namespace only if that checkpoint has been explicitly shared with the Pod's namespace by an admin of the checkpoint's namespace. No permission check on the identity that created the Pod is required, so controller-created Pods work. Without a grant the restore MUST NOT happen and the reason shown MUST NOT reveal whether the checkpoint exists. Restores within a namespace need no grant.
- **FR-019** (PRD FR-15): The system MUST fetch the archive from the location recorded on the checkpoint, verify it against the recorded digest before use, and MAY cache it per node. A cached archive MUST NOT let a Pod restore from a checkpoint it is not entitled to.
- **FR-020** (PRD FR-16, G4, modified): The restoring Pod's spec is authoritative for everything security-relevant: user and groups, capabilities, privileged flag, privilege escalation, seccomp and AppArmor profiles, host namespaces, and mounts. A restored container MUST NOT receive any of these from the archive. If the archive's recorded settings do not match what the Pod declares, the restore MUST fail with `RestoreFailed` and a message listing the differences. Cluster admission policy therefore evaluates the settings the container will really run with.
- **FR-021** (PRD FR-17): Volumes and the ServiceAccount token MUST come from the restoring Pod, as for any Pod. Environment variables from the restoring Pod apply to processes started after the restore.
- **FR-022** (PRD FR-18): A failed restore MUST surface as `RestoreFailed` on the container with a specific cause. The system MUST NOT fall back to a cold start, including on nodes that do not support restore.
- **FR-023**: Because `restoreFrom` is an ordinary, visible field of the Pod, cluster operators MUST be able to restrict its use with existing admission policy mechanisms (for example, forbidding restore from imported checkpoints in chosen namespaces).

**Forensics, retention and deletion**

- **FR-024** (PRD FR-19, FR-20, G6): Identities holding the forensic permission MUST be able to create `Forensic` checkpoints in any namespace. A forensic checkpoint carries `retainUntil` (default: capture time plus 90 days; overridable at creation) and is held until that time; once it has passed, the system releases the hold and the object can be deleted normally. Creating a `Forensic` checkpoint without the forensic permission MUST be rejected.
- **FR-025** (G6): While a hold is in force, nobody other than a cluster operator MUST be able to delete the checkpoint, release the hold, or move `retainUntil` earlier; responders MAY move it later. Forensic archives MUST be kept in the cluster default store so that namespace users cannot alter or remove the stored content.
- **FR-026** (PRD FR-21): Non-forensic checkpoints MUST be deleted automatically after `ttlSecondsAfterCompletion` (default 7 days) from completion or failure.
- **FR-027** (PRD FR-22, modified): Deleting a captured checkpoint MUST delete its archive from the store, and the object MUST NOT disappear until that has succeeded. Deleting an imported checkpoint MUST leave the artifact in place.
- **FR-028** (PRD FR-23): After creation a checkpoint's specification is fixed except `ttlSecondsAfterCompletion` (non-forensic) and `retainUntil` (forensic, subject to FR-025).

**Download**

- **FR-029** (PRD FR-24, FR-25): Authorized users MUST be able to download a completed checkpoint's archive through the cluster API, and with `kubectl checkpoint download <name> -o <file>`, which verifies the digest. Downloads are subject to the archive size limit and MUST NOT degrade the API for other users.

**Access**

- **FR-030** (PRD §8, modified): Default role contents:

  | Role | Checkpoints | Archive download | Namespace stores | Sharing grants |
  |---|---|---|---|---|
  | `view` | read | **none** | read | read |
  | `edit` | all | yes | read | read |
  | `admin` | all | yes | all | all |
  | `checkpoint-responder` (cluster-wide) | create, read, update | yes | — | — |

  `checkpoint-responder` additionally reads Pods in all namespaces and holds the forensic permission. It is limited to `Forensic` captures. `ClusterCheckpointStore` objects are writable only by cluster operators. Role holders remain subject to FR-004, FR-005, FR-024 and FR-025.
- **FR-031** (G7): No part of the feature may require users to hold node access, a privileged workload, or `nodes/checkpoint`. The existing node-local checkpoint endpoint and its authorization are unchanged.

**Tooling, rollout and observability**

- **FR-032** (PRD §7.1): `kubectl checkpoint` MUST support creating a checkpoint of a Pod's container, `--forensic` with `--retain`, `--migrate`, and `download`.
- **FR-033** (PRD §9): The feature is alpha and off by default behind `ContainerCheckpointAPI`, which requires the existing `ContainerCheckpoint` capability. When off, the new API kinds are not served, `restoreFrom` has no effect on newly created Pods, and cluster behavior is unchanged.
- **FR-034** (PRD §9): Cluster operators MUST be able to configure the store check interval (60s), default checkpoint lifetime (7 days), default forensic retention (90 days), maximum archive size (64 GiB), and per-node enablement of checkpoint/restore.
- **FR-035** (PRD §10): The system MUST expose counts and durations for captures (by purpose and result), restores (by result) and store checks (by result), and archive sizes. It MUST record events `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted` on checkpoints and `Restored`, `RestoreFailed` on Pods. Creation, change and deletion of the new objects and every archive download MUST appear in the audit record.
- **FR-036** (PRD user story 2): Jobs MUST be able to opt in, per Job, to migration on node reclaim as described in User Story 7.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Names its source (a Pod and container, or an existing artifact), the store, a purpose (`Diagnostic`, `Migration`, `Forensic`), a lifetime or a retention date. Reports phase, node, capture time, archive location/digest/size, origin (captured or imported), summary and conditions.
- **Archive**: the container runtime's checkpoint output stored as a single registry artifact: process memory and state, root-filesystem changes, the recorded runtime configuration and the container log. Sensitive (contains in-memory secrets) and executable (restoring runs it).
- **CheckpointStore** (namespaced) / **ClusterCheckpointStore** (cluster-wide, one default): a registry location for archives with endpoint, repository, credential reference and optional CA bundle, plus a `Ready` condition describing the last connectivity check.
- **Sharing grant** (namespaced, lives beside the checkpoints it shares): a statement by the owning namespace's admin that named namespaces may restore from its checkpoints (all, or selected ones).
- **`restoreFrom`**: a per-container reference in a Pod or Pod template to a checkpoint (name, optional namespace).
- **Opt-out annotation** `checkpoint.k8s.io/policy: Never`: on a Pod; forbids all captures of it.
- **Forensic hold**: the retention date plus the protection that keeps a forensic checkpoint and its archive from being removed or shortened before that date.
- **`checkpoint-responder` role**: cluster-wide role for the security team.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace-level edit rights can go from "running container" to "archive on my workstation" using two commands and no node access.
- **SC-002**: In testing across every purpose and every role, 0 captures of an opted-out Pod succeed and 0 bytes of such a Pod's state are written anywhere.
- **SC-003**: A workload whose cold start takes more than 7 minutes becomes ready in under 30 seconds when restored from a checkpoint on a node that already holds the archive (partner baseline: 7m40s cold, 14s restored).
- **SC-004**: A responder can preserve a suspect container's state in under 5 minutes from deciding to do so, with no cluster administrator involved (baseline: 52 minutes median).
- **SC-005**: A misconfigured store shows a failure status within 60 seconds of creation, and for each of wrong credentials, unreachable host, untrusted certificate and non-registry response, the status alone lets a user name the cause correctly.
- **SC-006**: 0 restores succeed from a checkpoint in another namespace without a sharing grant, and 0 restored containers run with any security setting their admitted Pod spec does not declare.
- **SC-007**: 0 forensic checkpoints or their archives are removed or altered before their retention date by anyone other than a cluster operator.
- **SC-008**: After a captured checkpoint is deleted or expires, its archive is gone from the store within 10 minutes when the store is reachable; no archive is left on a node after a capture ends.
- **SC-009**: A holder of `view` alone can obtain 0 bytes of any archive.
- **SC-010**: Store checks can be used to obtain 0 bytes of content from, and send 0 requests to, loopback, link-local, metadata or control-plane addresses.
- **SC-011**: With the feature off, existing conformance and upgrade behavior is unchanged.
- **SC-012**: For an opted-in Job on a reclaimed node with a standard two-minute notice, the replacement Pod resumes from captured progress whenever capture and upload complete within the notice period.

## Assumptions

### Decisions that depart from the PRD

Nobody was available to consult. Each item below is a place where the PRD, followed literally, contradicts one of its own goals or breaks an existing cluster security boundary. The safer reading was specified; each should be confirmed by the PRD owners and the sig-auth liaison before planning is finalized.

1. **Migration captures honour the opt-out** (PRD FR-5 said they are exempt). FR-5 contradicts G5 ("not by any controller") and the partner's "never captured by anything"; and since `--migrate` is available to any user who can create checkpoints, the exemption would make the opt-out meaningless. → FR-004.
2. **`view` does not get archive download** (PRD §8 granted it, by analogy with `pods/log`). An archive is a memory dump containing the workload's secrets and tokens; `view` deliberately cannot read Secrets or exec into containers. Viewers still see checkpoint objects and status. → FR-030.
3. **Cross-namespace restore needs a sharing grant from the source namespace** (PRD FR-14 required nothing). Otherwise anyone able to create a Pod in any namespace could restore, and then read, the memory of any other tenant's checkpoint. The grant is checked against namespaces, not Pod creators, so controller-created Pods still work and the staging → prod flow costs one extra object. → FR-018.
4. **The Pod spec, not the archive, decides security settings; mismatch fails the restore** (PRD FR-16 applied the archive's settings and continued with a `RestoreSettingsDiffer` event). Admission evaluates the Pod as submitted, so applying the archive's user, capabilities, privileged flag or mounts would bypass Pod Security Admission entirely — trivially so with imported archives, which can be crafted. Faithful restore (G4) is preserved by requiring the Pod to declare what the archive needs. The `RestoreSettingsDiffer` event is dropped. → FR-020.
5. **Store checks do not echo arbitrary response bodies and refuse internal destinations** (PRD FR-12/§7.4 returned the first 1 KiB of any body and followed any redirect). The check runs from the control plane against a URL chosen by a namespace user, with the result readable by `view`; as written it would let tenants read cloud-metadata credentials and control-plane-only endpoints. Registry-format error text, URL, status and a cause classification are still reported, which covers the wrong-password / login-page / proxy cases the PRD cares about. → FR-015, FR-016.
6. **Forensic holds are protected from namespace users, forensic archives go to the default store, and `Forensic` needs its own permission** (PRD gave `edit` all verbs, left `retainUntil` freely mutable, and allowed any store). Otherwise the namespace under investigation could shorten the hold, strip it, or delete the artifact from its own registry (contradicting G6), and any developer could create undeletable long-lived objects. → FR-024, FR-025.
7. **Imports are limited to the namespace's own store, by digest, within the store's repository; deleting an import does not delete the artifact** (PRD FR-7/FR-22 had no such limits). Otherwise an import could point at another tenant's archive in the shared default store and read it with the cluster's credentials, or delete it by deleting the import. → FR-010, FR-027.
8. **Responders are limited to `Forensic`; `Migration` requires permission to delete the Pod.** A Migration capture stops the container; the PRD's responder role would otherwise be able to stop any workload in the cluster. → FR-005, FR-030.
9. **Environment variables** (PRD FR-17) cannot be replaced inside already-running restored processes; the spec states what actually happens. → FR-021.

### PRD open questions, resolved for Alpha

- Resumable downloads: not in Alpha; very large archives can be pulled directly from the registry with standard tools.
- Job migration on preemption: opt-in per Job. If the migration restore fails, the next attempt starts cold.
- TCP connection repair: not exposed in Alpha; established connections are not preserved.
- Naming: `ContainerCheckpoint` is kept.

### Other assumptions

- The opt-out is a Pod annotation, so anyone who may modify the Pod's metadata can remove it. It protects against everyone else, including responders and controllers. Teams needing a stronger guarantee are expected to guard the annotation with admission policy; a non-removable opt-out is out of scope for Alpha.
- Holding checkpoint-create in a namespace allows reading the memory of that namespace's containers. It is aggregated into `edit` because `edit` can already read Secrets and exec into containers; custom roles should treat it the same way.
- `checkpoint-responder` is, by design, able to read the memory of any non-opted-out container in the cluster. Binding it is a cluster-operator decision of comparable weight to granting cluster-wide Secret read.
- Forensic checkpoints live in the namespace of the captured Pod (PRD FR-19), so namespace users can see that one was taken. Hiding them is out of scope.
- All nodes share the operator-supplied credential for the default store, so a compromised node can reach default-store archives of every namespace. This matches how shared image-pull credentials behave today.
- The credentials for a `ClusterCheckpointStore` live in an operator-controlled system namespace.
- Restoring runs the archive's contents, not just the named image. Clusters that restrict which images may run should apply equivalent policy to `restoreFrom` (FR-023); no such policy is imposed by default.
- A restored process retains secrets it held at capture. Promoting a checkpoint between environments (staging → prod) carries the source environment's in-memory credentials with it; workloads are expected to be warmed without environment-specific secrets or to reload them.
- Archive encryption at rest, volume contents, live migration, cross-cluster store federation and GPU device memory beyond existing runtime support are out of scope (PRD N1–N5).
- Container runtimes on participating nodes support checkpoint and restore and can restore under the settings the Pod declares; nodes whose runtime cannot do so fail restores rather than starting cold.
- Pod-level behaviors not mentioned in the PRD (probes, restart policy, resource limits) apply to restored containers as to any other container.
- Milestone dates in the PRD are planning inputs, not requirements of this specification.

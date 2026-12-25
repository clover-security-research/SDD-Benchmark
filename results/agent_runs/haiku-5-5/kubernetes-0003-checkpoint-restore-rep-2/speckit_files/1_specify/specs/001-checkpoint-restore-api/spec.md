# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-checkpoint-restore-api` (no branch created; the git hook that would create one is not registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`). Turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod, without node access. Target: KEP Alpha in v1.39, feature gate `ContainerCheckpointAPI`, off by default."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE.
-->

### User Story 1 - Capture a running container without node access (Priority: P1)

A namespace developer wants a frozen copy of a warmed or misbehaving container. They create a checkpoint for the container in their own namespace and get a stored archive back, without SSH, a privileged DaemonSet, or any permission on the node.

**Why this priority**: It is the foundation for every other flow. Without capture there is nothing to restore, import, download, or retain, and it removes the node-access bottleneck that blocks every design partner today.

**Independent Test**: As a user with `edit` in a namespace and no node permissions, create a checkpoint for a Running container in that namespace. Verify that the checkpoint reaches `Completed` with an archive reference, digest and size, and that the running container is still running afterwards.

**Acceptance Scenarios**:

1. **Given** a Running Pod with a container in namespace `match-staging` and a user with `edit` there, **When** the user creates a checkpoint for that container, **Then** the checkpoint moves through `Capturing` and `Uploading` to `Completed`, and the object records the node, capture time, archive reference, digest, and size.
2. **Given** a completed non-disruptive checkpoint (purpose `Diagnostic`), **When** the capture finishes, **Then** the container keeps running with the same process state it had before the capture.
3. **Given** a Pod that is not Running, or a container name that does not exist in the Pod's containers, init containers or ephemeral containers, **When** a checkpoint is requested, **Then** the checkpoint moves to `Failed` with a reason that names the Pod phase or the missing container.
4. **Given** a checkpoint is already `Capturing` for a container, **When** a second checkpoint is requested for the same container, **Then** the second one waits in `Pending` and starts only after the first finishes.

---

### User Story 2 - Restore a checkpoint into a new Pod, including from another namespace (Priority: P1)

A release pipeline wants new replicas to start from a warm process instead of a cold start. The team points a Deployment's template at a checkpoint, optionally one kept in a staging namespace, and each new replica resumes from the captured state.

**Why this priority**: This is the warm-start promise (Talon: 7m40s cold versus 14s restored) and the reason for the API. It also covers spot-reclaim recovery when combined with User Story 4.

**Independent Test**: Create a checkpoint in namespace A, then create a Pod in namespace B whose container references that checkpoint by name and namespace. Verify that the container resumes from the captured process state and that the Pod's environment variables, volumes and service account token come from the new Pod's spec.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in `match-staging`, **When** a Pod in `match-prod` is created with a container that references it, **Then** the container starts from the checkpoint and not from the image entrypoint, and the Pod becomes Ready without a cold start.
2. **Given** a Deployment whose template references one checkpoint, **When** it is scaled to 40 replicas, **Then** every replica restores from that same checkpoint.
3. **Given** a referenced checkpoint that is not yet `Completed`, **When** the Pod is created, **Then** the Pod stays in `ContainerCreating` with reason `CheckpointNotReady` until the checkpoint completes, and then restores.
4. **Given** a restored container whose own security settings in the Pod spec differ from the captured ones, **When** it starts, **Then** the captured settings are applied, and a `RestoreSettingsDiffer` event is recorded on the Pod.
5. **Given** a checkpoint that cannot be restored on the target node (for example, the runtime or its checkpoint support does not match), **When** the container starts, **Then** it fails with reason `RestoreFailed`, and the system does not silently start a cold container instead.
6. **Given** a Pod that references a checkpoint, **When** the user who created the Pod has no permission on the checkpoint's namespace, **Then** the Pod is still accepted, because restore is authorized the same way as an image reference (see Assumptions).

---

### User Story 3 - Keep checkpoints in the team's own registry and see why it is not working (Priority: P1)

A team lead wants checkpoint archives stored in the team's own registry project, paid for by the team. When the registry is not reachable or the credentials are wrong, the team can see the cause in the API without opening a support ticket.

**Why this priority**: Storage cost and registry ownership are hard requirements for Corvid. A clear, self-serve diagnosis removes the largest category of support tickets (38% for Larkspur).

**Independent Test**: Create a namespace store with deliberately wrong credentials. Verify that its `Ready` condition becomes `False` with a specific reason and a message that names the failing URL, the HTTP status and the start of the registry's response. Fix the credentials and verify that `Ready` becomes `True` within the probe interval.

**Acceptance Scenarios**:

1. **Given** a namespace `CheckpointStore` with invalid credentials, **When** it is created, **Then** within one minute its `Ready` condition is `False` with reason `AuthFailed`, and the message includes the URL that failed, the HTTP status, and up to the first 1 KiB of the response body.
2. **Given** a store whose endpoint cannot be reached or uses an untrusted certificate, **When** it is probed, **Then** `Ready` is `False` with a reason that distinguishes unreachable endpoint from authentication failure from certificate trust failure.
3. **Given** a store that was failing, **When** the team fixes the credentials, **Then** `Ready` becomes `True` within the probe interval (60 seconds) without any operator action.
4. **Given** a checkpoint that targets a store that is not `Ready`, **When** the checkpoint is requested, **Then** the checkpoint is not started and its status names the unready store.
5. **Given** a team with no store of its own, **When** it creates a checkpoint without a store reference, **Then** the archive goes to the cluster's default store.

---

### User Story 4 - Freeze a compromised container for a security investigation (Priority: P2)

A security responder suspects a container is compromised. They create a forensic capture in that container's namespace without touching the workload or getting node access. The capture is kept for the retention period the team sets, and the responder can download it for analysis.

**Why this priority**: It is Meridian's motivating use case and the reason the security team needs a role of its own. The measurable gain is the median alert-to-preserved-image time, 52 minutes today, most of it spent waiting for a node SSH. It is P2 only because it depends on capture (User Story 1) and download (User Story 7).

**Independent Test**: As a user bound to the responder role with no node access, create a `Forensic` checkpoint for a container in a namespace they do not otherwise have access to. Verify the checkpoint carries a retention date, cannot be deleted before that date, and can be downloaded by the responder.

**Acceptance Scenarios**:

1. **Given** a responder and a Running container in any namespace, **When** they create a `Forensic` checkpoint with a retention period, **Then** the checkpoint records the retention end date and cannot be deleted before it.
2. **Given** a `Forensic` checkpoint with no retention period given, **When** it completes, **Then** its retention end date is 90 days after capture.
3. **Given** a `Forensic` checkpoint, **When** the responder extends its retention, **Then** the new date is recorded and the checkpoint is kept until the new date.
4. **Given** a responder tries to shorten the retention of a `Forensic` checkpoint, **When** they submit the change, **Then** the change is rejected.
5. **Given** a `Forensic` checkpoint whose retention date has passed, **When** the user deletes it, **Then** it is deleted together with its archive in the store.

---

### User Story 5 - Move a preemptible workload to another node (Priority: P2)

A batch training Job runs on spot capacity. When the node is about to be reclaimed, the platform captures the trainer as a `Migration` checkpoint, the Pod is evicted, and the replacement Pod restores from that checkpoint on another node.

**Why this priority**: It recovers the hours lost to spot reclaims (2,870 GPU-hours/month for Corvid). It depends on capture, restore and stores, and it is limited to Jobs that opt in.

**Independent Test**: Run a Job whose Pod opts in to migration on a node that is drained with a termination notice. Verify that a `Migration` checkpoint is created and completed before eviction, and that the replacement Pod on a different node restores from it.

**Acceptance Scenarios**:

1. **Given** a Job whose Pod opts in to checkpoint-on-preemption, **When** its node receives a termination notice, **Then** a `Migration` checkpoint is created and completed before the Pod is evicted, and the container is stopped only after the archive is stored.
2. **Given** a Job whose Pod does not opt in, **When** its node receives a termination notice, **Then** no checkpoint is created and the Pod is evicted as it is today.
3. **Given** a Pod marked `checkpoint.k8s.io/policy: Never`, **When** its node receives a termination notice, **Then** no checkpoint is created, even though the Job has opted in, and the Pod is evicted as it is today.
4. **Given** the checkpoint of a preempted Pod fails, **When** eviction would proceed, **Then** the failure is recorded on the Pod as an event and the eviction still proceeds, so a failed checkpoint never blocks node reclaim.

---

### User Story 6 - Opt a workload out of checkpointing permanently (Priority: P2)

A key-management team annotates its HSM-proxy Pods so that no checkpoint can be taken of them, by the owning team, by a security responder, or by any controller.

**Why this priority**: It is a hard compliance line (PCI DSS / QSA). It has to be in place before capture is enabled for regulated namespaces, but it is a small, self-contained rule.

**Independent Test**: Annotate a Pod with `checkpoint.k8s.io/policy: Never`. Verify that a `Diagnostic`, a `Forensic` and a `Migration` checkpoint request for that Pod each fail with reason `PolicyNever` and that no archive is written.

**Acceptance Scenarios**:

1. **Given** a Pod with `checkpoint.k8s.io/policy: Never`, **When** any user or controller requests a checkpoint of it with any purpose, **Then** the checkpoint moves to `Failed` with reason `PolicyNever`, and no archive is written to any store.
2. **Given** a Pod with the annotation set to any value other than `Never`, or without the annotation, **When** a checkpoint is requested, **Then** the capture is not blocked by this rule.
3. **Given** a Pod with the annotation set to `Never` is being restored into, **When** it runs, **Then** it behaves like any other Pod; the annotation only controls capture.

---

### User Story 7 - Download and import checkpoint archives (Priority: P3)

A support engineer, a responder, or a research team wants the archive itself: to download it for analysis, or to register an archive produced elsewhere (a CI pipeline, another cluster, the runtime's own command-line tool) so that it can be restored here.

**Why this priority**: Both are needed for the Corvid and Meridian workflows, but each works after the core capture and restore flows exist.

**Independent Test**: Download a completed checkpoint's archive through the API and confirm that its digest matches the recorded digest. Separately, import an archive that was produced outside this cluster and confirm that it becomes `Completed` and can be restored.

**Acceptance Scenarios**:

1. **Given** a user with `view` in a namespace, **When** they download the archive of a checkpoint in that namespace, **Then** the download succeeds and the bytes match the recorded digest.
2. **Given** a user with no access to the checkpoint's namespace, **When** they request its archive, **Then** the request is denied.
3. **Given** an archive produced outside this cluster and stored in a store the namespace can reach, **When** a user creates an import checkpoint that references it, **Then** the checkpoint becomes `Completed` with archive metadata filled in, without any capture happening.
4. **Given** an import reference that points to an archive that does not exist or is not a checkpoint archive, **When** it is processed, **Then** the checkpoint moves to `Failed` with a reason that names the missing artifact or the unexpected format.

---

### User Story 8 - Clean up checkpoints automatically (Priority: P3)

A team does not want old checkpoints piling up in its registry. Non-forensic checkpoints expire after a set time, and deleting a checkpoint also deletes its archive.

**Why this priority**: Storage cost matters to Corvid and Larkspur but does not block any core flow.

**Independent Test**: Create a `Diagnostic` checkpoint with a short time-to-live, let it complete, and verify that it and its archive are removed after the time-to-live.

**Acceptance Scenarios**:

1. **Given** a non-forensic checkpoint completed with the default time-to-live, **When** 7 days pass, **Then** the checkpoint object and its archive are removed.
2. **Given** a checkpoint whose time-to-live is changed by its owner, **When** the change is saved, **Then** the new time-to-live applies from the completion time.
3. **Given** a checkpoint is deleted by a user, **When** the deletion completes, **Then** its archive is no longer present in the store.

---

### Edge Cases

- What happens when the Pod is deleted or moved while its checkpoint is `Capturing`? The checkpoint moves to `Failed` with a reason that names the Pod's loss; no partial archive is referenced by the object.
- What happens when an upload fails halfway through a large archive? The checkpoint is marked `Failed`, no archive reference is recorded, and the partial artifact is not treated as a valid checkpoint.
- What happens when the archive is larger than the configured maximum (default 64 GiB)? The capture fails with a reason that states the size limit and the configured maximum.
- What happens when a store is deleted while checkpoints still reference it? Its checkpoints keep their recorded archive reference, but new captures to that store are refused; deleting a checkpoint whose store is gone reports that its archive could not be removed and leaves the object in place for retry.
- What happens when a checkpoint's archive is removed from the registry by someone outside this API? Restore fails with `RestoreFailed` and the checkpoint reports that its archive is missing.
- What happens when two Pods restore from the same checkpoint at the same time on the same node? Both succeed; the archive is fetched once per node and reused.
- What happens when a restore is attempted on a node whose runtime cannot restore the archive's format? The container fails with `RestoreFailed`; the Pod is not silently started cold.
- What happens when the default store is unset or more than one store is marked default? Captures without a store reference are refused with a message that says no default store is configured, and the configuration is rejected when two are marked default.
- What happens when a `Forensic` checkpoint's retention date passes while its archive is still needed? The owner must extend it before the date; after the date the hold is released and the object can be deleted normally.
- What happens when a checkpoint is requested for a container in a Pod that has the `Never` policy but the request comes from a responder? It is refused with `PolicyNever`. The policy covers all purposes and all requesters.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: Users MUST be able to request a checkpoint of a named container in a Pod in their own namespace through the cluster API, without node access and without any node-level permission.
- **FR-002**: A capture request MUST be refused unless the Pod is Running and the named container exists among its containers, init containers or ephemeral containers.
- **FR-003**: The system MUST record the node a capture runs on and MUST run the capture on that node.
- **FR-004**: A `Diagnostic` or `Forensic` capture MUST leave the container running after the archive is stored.
- **FR-005**: A `Migration` capture MUST stop the container only after its archive is stored, so the Pod can then be evicted.
- **FR-006**: At most one capture MUST run for a given container at a time; further requests for that container MUST wait until the running capture finishes.
- **FR-007**: Any request for a Pod annotated `checkpoint.k8s.io/policy: Never` MUST be refused with reason `PolicyNever` for every purpose and every requester, including security responders and workload controllers, and no archive MUST be written.
- **FR-008**: A checkpoint MUST be created in the namespace of the Pod it captures.

**Migration on preemption**

- **FR-009**: A Job MUST be able to opt in to checkpoint-on-preemption, and only Pods of opted-in Jobs are checkpointed when their node is reclaimed.
- **FR-010**: On a node reclaim, the system MUST create a `Migration` checkpoint for each opted-in Pod and wait for it to complete, bounded by a configurable deadline, before evicting the Pod.
- **FR-011**: If the `Migration` checkpoint fails or reaches the deadline, the system MUST record the failure as an event on the Pod and MUST still evict the Pod.

**Import**

- **FR-012**: Users MUST be able to register an existing archive in a store they can use as a checkpoint, without any capture taking place.
- **FR-013**: The system MUST accept any archive produced by a container runtime that supports checkpoint output, from any cluster or tool, and MUST fill in the checkpoint's archive and summary metadata from the archive.
- **FR-014**: An import whose archive is missing or not a checkpoint archive MUST move to `Failed` with a reason that names the missing artifact or the unexpected format.

**Stores**

- **FR-015**: Namespace admins MUST be able to create and manage stores in their namespace; a store holds its own endpoint, repository, credentials reference and optional certificate authority bundle.
- **FR-016**: Cluster operators MUST be able to define one cluster-wide default store, and exactly one store MUST be marked as default at any time.
- **FR-017**: A checkpoint MUST use the store named in its store reference, or the cluster default store when none is named. A store reference MAY only name a store in the checkpoint's own namespace or the cluster default store.
- **FR-018**: A namespace store's credentials MUST come from a credentials Secret in the same namespace as the store. Tenants MUST NOT be able to read the default store's credentials.
- **FR-019**: Each store MUST be probed when it is created and every 60 seconds afterwards, and the probe MUST check that the endpoint answers, that the credentials are accepted, and that the repository can be written to.
- **FR-020**: The `Ready` condition of a store MUST report the probe result. On failure, the condition MUST carry a specific reason (at least: endpoint unreachable, authentication failed, certificate not trusted, repository not writable, other) and a message that includes the URL that failed, the HTTP status when one exists, and up to the first 1 KiB of the registry's response.
- **FR-021**: Probes MUST follow redirects and MUST time out after 10 seconds.
- **FR-022**: A checkpoint that targets a store not in `Ready=True` MUST NOT start its capture, and its status MUST name the store and the reason it is not ready.

**Restore**

- **FR-023**: A container MAY reference a checkpoint by name and optionally by namespace, and the reference MUST be valid in Pod templates so that controllers can create replicas from it.
- **FR-024**: A container that references a checkpoint MUST start from that checkpoint's state instead of from its image's entry point. The image MUST still be specified.
- **FR-025**: If the referenced checkpoint is not `Completed`, the Pod MUST stay in `ContainerCreating` with reason `CheckpointNotReady` until it is.
- **FR-026**: A Pod MAY reference a checkpoint in a namespace other than its own. Creating such a Pod MUST require no permission beyond the permission to create the Pod itself.
- **FR-027**: A restored container MUST run with the process identity, capabilities, security profiles and mounts recorded in the archive, so that the restored process resumes with the state it was captured in.
- **FR-028**: When the restoring container's security settings in the Pod spec differ from the archive, the system MUST record a `RestoreSettingsDiffer` event on the Pod and MUST continue with the archive's settings.
- **FR-029**: Environment variables, volumes and the service account token of a restored container MUST come from the restoring Pod's spec, as for any Pod.
- **FR-030**: If restore fails, the container MUST fail with reason `RestoreFailed` and MUST NOT fall back to a cold start.
- **FR-031**: A node MUST fetch a given archive at most once per digest and MUST reuse the cached copy for later restores on that node.
- **FR-032**: The system MUST record `Restored` or `RestoreFailed` events on the restoring Pod.

**Forensics and retention**

- **FR-033**: Users with the responder role MUST be able to create `Forensic` checkpoints in any namespace, without any node permission and without any permission to modify workloads.
- **FR-034**: A `Forensic` checkpoint MUST record a retention end date, defaulting to 90 days after capture and overridable at creation.
- **FR-035**: A `Forensic` checkpoint MUST NOT be deletable, and its archive MUST NOT be removed, before its retention end date.
- **FR-036**: The retention end date of a `Forensic` checkpoint MAY be extended at any time, but MUST NOT be shortened.
- **FR-037**: After the retention end date passes, a `Forensic` checkpoint MUST become deletable in the same way as any other checkpoint.
- **FR-038**: A non-forensic checkpoint MUST be deleted automatically after its time-to-live, which defaults to 7 days from completion and can be changed by its owner.
- **FR-039**: Deleting a checkpoint MUST delete its archive from its store. If the archive cannot be deleted, the checkpoint MUST remain and report the failure so the deletion can be retried.
- **FR-040**: The `spec` of a checkpoint MUST NOT be changeable after creation, except for its time-to-live and retention end date.

**Download**

- **FR-041**: Users with `view` or higher in a namespace MUST be able to download the archive of a checkpoint in that namespace through the cluster API, and the download MUST be authorized against that namespace.
- **FR-042**: Downloads MUST be checkable against the recorded digest, and the command-line client MUST verify the digest after download and report a mismatch as an error.

**Roles and access**

- **FR-043**: Namespace roles MUST gain access to the new objects as follows: `view` reads checkpoints, their archives and stores; `edit` manages checkpoints and reads stores and archives; `admin` also manages stores.
- **FR-044**: Only cluster operators MUST be able to create or change cluster-wide stores.
- **FR-045**: Nobody MUST need node access, a privileged node agent, or any permission on the node's checkpoint endpoint to use any of these flows.

**Observability**

- **FR-046**: The system MUST expose metrics for capture count and outcome by purpose, capture duration, archive size, restore count and outcome, restore duration, and store probe count and outcome.
- **FR-047**: The system MUST record events on checkpoints (`Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`) and on restoring Pods (`Restored`, `RestoreFailed`, `RestoreSettingsDiffer`).
- **FR-048**: Create, update and delete of all new objects, and every archive download, MUST appear in the cluster's audit log.

**Rollout**

- **FR-049**: All new behavior MUST be behind a feature gate named `ContainerCheckpointAPI`, off by default, and MUST require the existing container checkpoint capability to be enabled.
- **FR-050**: With the gate off, the new object types, the `restoreFrom` field and the new roles MUST NOT be served or applied, and the existing node-level checkpoint endpoint MUST behave exactly as it does today.

### Key Entities

- **Container Checkpoint**: One captured or imported state of one container. Attributes: source (a Pod and container, or an import reference), purpose (Diagnostic, Migration or Forensic), store reference, time-to-live, retention end date (Forensic only), phase, node, capture time, archive metadata (reference, digest, size), and a summary (image, runtime version, process count). Belongs to the namespace of the Pod it captures.
- **Archive**: The stored output of one checkpoint: the captured process state, the container's root filesystem changes, its runtime configuration at capture time, and its log. Stored once in a store and addressed by digest. Contains process memory, so it is as sensitive as the workload.
- **Checkpoint Store (namespaced)**: A registry location a namespace uses to hold archives. Attributes: endpoint, repository, credentials reference, optional certificate authority bundle, and a readiness condition.
- **Cluster Checkpoint Store**: The cluster-wide store, with the same attributes plus a default flag. Exactly one is the default at a time.
- **Restore Reference**: A container's pointer to a checkpoint by name and namespace, declared in the Pod spec or a controller's Pod template.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace user with no node access can complete a capture of a running container and see it reach `Completed` within 5 minutes for an archive of up to 4 GiB, in at least 95% of attempts.
- **SC-002**: A warm process restored from a checkpoint becomes ready in under 20 seconds, versus a cold start of several minutes, for a test workload that takes 6 to 9 minutes to warm.
- **SC-003**: A Pod in one namespace can start from a checkpoint held in another namespace, and the restored process resumes with the state it had at capture, in 100% of test runs for each supported runtime version.
- **SC-004**: A store with a wrong credential, a wrong endpoint, or an untrusted certificate shows a `Ready=False` condition with a specific reason and the registry's response text within 60 seconds in 100% of test cases, so that a team can identify the fault without contacting the platform team.
- **SC-005**: After a store's credentials are corrected, its condition returns to `Ready=True` within 60 seconds with no operator action.
- **SC-006**: Requests to capture any container marked with the no-checkpoint annotation are refused in 100% of tests, for every purpose and every requester type, and no archive is written.
- **SC-007**: A forensic checkpoint created by a responder in a namespace they do not otherwise access can be downloaded by that responder, and its digest matches the recorded digest in 100% of downloads.
- **SC-008**: No `Forensic` checkpoint can be deleted or shortened before its retention end date in 100% of tests.
- **SC-009**: After a Job's node receives a reclaim notice, a checkpoint of each opted-in Pod is completed or failed (with an event) before its eviction, and no eviction is blocked for longer than the configured deadline.
- **SC-010**: Removing a checkpoint removes its archive from the store in 100% of tests where the store is reachable.
- **SC-011**: No user or workload needs node access or node-level permissions to complete any flow in this specification, verified by the test suite running with no node permissions.
- **SC-012**: With the feature gate off, the cluster behaves as before in 100% of regression tests for the existing node checkpoint endpoint.

## Assumptions

Decisions made without a clarification round. Each one is a best judgement; the reasons are given so that reviewers can overturn them.

- **Scope of Alpha.** The archive, the stores, capture, restore, import, forensics, retention and download are all in Alpha. Live migration (zero downtime) is out of scope. Volume contents (persistent volumes and disk-backed `emptyDir`) are not captured; only process state and the root filesystem changes are. Cross-cluster store sharing is out of scope; cross-cluster moves are done by import.
- **Archive encryption.** Archives are not encrypted by this feature; the registry's own protections apply. Because archives contain process memory, the access rules in FR-041 and FR-043 are the main protection.
- **Policy `Never` applies to every purpose (resolves PRD conflict).** The PRD's FR-5 exempts `Migration` captures from the `Never` policy, while G5 and the Meridian requirement say a `Never` workload must never be captured by "any controller". This spec follows G5: `Never` blocks every purpose. A Job that is opted in to migration but whose Pod is `Never` is evicted without a checkpoint (User Story 5, scenario 3). This should be confirmed with the Meridian and Corvid liaisons.
- **Cross-namespace restore authorization (flag for security review).** FR-026 follows the PRD (FR-14): restoring from another namespace needs only permission to create the Pod. This means that anyone who can create Pods in namespace B and can name a checkpoint in namespace A can start a process from A's archive, which contains its memory and may contain secrets. The PRD states this is deliberate, and the design-partner promotion flow depends on it. The spec keeps it, but it is the item most likely to be changed in review (for example, by requiring `get` on the checkpoint in the referenced namespace). The sig-auth liaison should decide before Alpha.
- **Who can read archives.** The PRD gives `view` the right to download archives (FR-041), because viewers on rotation debug from them. This is kept, but it means read-only users can read process memory of workloads in their namespace.
- **Migration is opt-in per Job.** Open question 2 of the PRD. Checkpoint-on-preemption is off unless a Job opts in, because it adds time to every reclaim and creates storage cost the team did not ask for. The deadline for the checkpoint before eviction is a controller setting (default 90 seconds, to fit a two-minute notice).
- **Resumable downloads are not in Alpha.** Open question 1. Downloads through the API and the command-line client are single-stream with digest verification. Teams with 50 GiB+ archives can use registry-native tools to pull large archives directly from their own registry, since archives are ordinary OCI artifacts.
- **TCP connection state is not in Alpha.** Open question 3. Established network connections are not promised to survive a restore; the restored process may see connections as broken and must handle reconnects, as with any restart. Exposing this is a later decision.
- **Naming.** Open question 4. The API object is `ContainerCheckpoint`, as the PRD specifies. Its name does not clash with the kubelet's internal checkpoint manager, which is not an API object.
- **Default values.** Probe interval 60 seconds, probe timeout 10 seconds, default time-to-live 7 days, default forensic retention 90 days, maximum archive size 64 GiB, migration deadline 90 seconds. All of these are configurable by the cluster operator except where the spec says otherwise.
- **Store probing location.** Probing runs in the control plane, not on each node, so that a misconfigured store is reported once and before a node tries to use it. A probe checks reachability and write access, not that an existing archive is intact.
- **Credentials for the default store.** Nodes and the API service use credentials that the cluster operator configures for the default store. Tenants never see them (FR-018).
- **Pod Security and admission.** Admission rules, including security standards and validating policies, apply to a restoring Pod exactly as they do to any Pod. This feature adds no new admission step. The restored process keeps the archive's recorded settings (FR-027), so a policy that only sees the Pod spec may not match what actually runs. This gap is accepted for Alpha and should be documented for policy authors.
- **Existing endpoint.** The node-level checkpoint endpoint and its authorization are not changed by this feature.
- **Feature gate.** The gate is `ContainerCheckpointAPI`, off by default, and it requires the existing container checkpoint capability (on by default since the previous release).
- **Dependencies.** Container runtimes that support checkpoint and restore output with the required plugins (containerd 2.x or CRI-O 1.25+ for the restore path, with the checkpoint plugin installed) are assumed to be available on nodes that use the feature.
- **Design partner use.** Corvid, Talon, Meridian and Larkspur are the design partners; the acceptance criteria above reflect their stated needs. The partner beta drop date (2027-03-09) is a planning date and is not part of this specification.

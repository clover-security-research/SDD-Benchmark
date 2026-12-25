# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-checkpoint-restore-api` (no branch created: no git extension hook is installed)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)"

## Scope & Context

Today a container can be checkpointed only through a node-local endpoint that requires node-level administrative access. The resulting archive stays on the node, and there is no supported way to restore it through the cluster. This feature turns checkpointing into a namespaced, API-driven capability: a user captures a running container, the archive is stored in the cluster's default store or in the team's own OCI registry, and the archive can be restored into a new Pod on any node, including in another namespace. The feature ships as Alpha behind the `ContainerCheckpointAPI` gate, off by default, and depends on the existing `ContainerCheckpoint` runtime capability.

Design partners driving the requirements: a spot-capacity GPU training platform (migrate preempted jobs, team-owned registries, import CI-built checkpoints), a game backend (warm in staging, restore in production), a payments processor (forensic capture without node access, long retention, hard exclusion of key-management pods), and a managed Kubernetes provider (self-service registry troubleshooting).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container without node access (Priority: P1)

A namespace developer takes a checkpoint of one container in a running Pod in their own namespace by creating a checkpoint object. The container keeps running. The archive is stored in the store they chose, or in the cluster default store if they chose none, and the checkpoint reports `Completed` with a digest and size they can verify.

**Why this priority**: Capture is the foundation for every other story, and it is the change that removes the need for node access (the core problem).

**Independent Test**: As a user with `edit` in a namespace and no node access, create a checkpoint of a running container in a Pod in that namespace. Verify the checkpoint reaches `Completed`, the container's process keeps running, and the archive digest matches the checkpoint's recorded digest.

**Acceptance Scenarios**:

1. **Given** a running Pod with a container and a user with `edit` in its namespace, **When** the user creates a checkpoint naming the Pod and container, **Then** the checkpoint moves through `Capturing` and `Uploading` to `Completed`, and its status records the node, capture time, archive reference, digest, size and a summary (image, runtime, process count).
2. **Given** a completed non-disruptive capture, **When** the checkpoint finishes, **Then** the original container is still running with the same process identifiers.
3. **Given** a Pod that is not `Running`, or a container name that does not exist in the Pod's containers, init containers or ephemeral containers, **When** the user creates a checkpoint for it, **Then** the checkpoint fails immediately with a message naming the Pod phase or the container names that do exist.
4. **Given** a checkpoint already `Capturing` for a container, **When** a second checkpoint is requested for the same container, **Then** the second one waits in `Pending` and starts only after the first finishes.

---

### User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

A developer restores a checkpoint into a new Pod by naming it in the container's restore field. The new container resumes from the captured state instead of starting from its image entrypoint. The checkpoint can live in a different namespace than the Pod, so a warmed workload verified in a staging namespace can be promoted into production.

**Why this priority**: Restore is what turns a captured state into time saved. Cross-namespace restore is the reason one design partner wants the feature.

**Independent Test**: Capture a warmed container in namespace A, then create a Pod in namespace B that names that checkpoint. Verify the Pod's container starts from the checkpoint and that its observable process state matches the state at capture (same process tree and open state).

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in namespace A, **When** a Pod in namespace B names it in a container's restore field, **Then** the container starts from the checkpoint's archive and not from the image entrypoint.
2. **Given** a restoring Pod whose checkpoint is not yet `Completed`, **When** the Pod is scheduled, **Then** it stays in `ContainerCreating` with reason `CheckpointNotReady` until the checkpoint completes, and it does not start a cold container.
3. **Given** a checkpoint whose archive was created with a particular security context (user, capabilities, seccomp/AppArmor profile, mounts), **When** a restoring container specifies a different security context, **Then** the container runs with the archived settings, the Pod receives a `RestoreSettingsDiffer` event, and the Pod is not rejected.
4. **Given** a restore whose runtime cannot restore the archive (runtime mismatch or missing CRIU plugin), **When** the container starts, **Then** the container fails with reason `RestoreFailed`, and the kubelet does not fall back to a cold start.
5. **Given** a Deployment whose template restores every replica from one checkpoint, **When** the Deployment scales up, **Then** each new replica restores from the same archive, and the archive is fetched once per node and reused from a local cache.
6. **Given** a restoring Pod, **When** it starts, **Then** its environment variables, volumes and service account token come from the restoring Pod's spec, not from the archive.

---

### User Story 3 - Opt-out workloads are never captured (Priority: P1)

A key-management team marks its HSM-proxy Pods so that no checkpoint can ever be taken of them. Any request to capture such a Pod fails, whoever makes it: the owning team, security responders, or any controller, including the spot-reclaim migration path.

**Why this priority**: The payments processor treats this as a regulatory hard line; a capture of such a Pod is a compliance failure, not a degraded feature.

**Independent Test**: Mark a Pod with the opt-out annotation. As a developer, as a security responder, and with a migration-purpose request, attempt to capture it. Verify every attempt fails with reason `PolicyNever` and that no archive is written to any store or to the node.

**Acceptance Scenarios**:

1. **Given** a Pod with the opt-out annotation, **When** a namespace developer requests a diagnostic capture, **Then** the checkpoint fails with reason `PolicyNever` and nothing is written.
2. **Given** a Pod with the opt-out annotation, **When** a security responder requests a forensic capture, **Then** the checkpoint fails with reason `PolicyNever` and nothing is written.
3. **Given** a Pod with the opt-out annotation, **When** a controller requests a migration-purpose capture, **Then** the checkpoint fails with reason `PolicyNever`, and the controller falls back to its normal eviction behavior.
4. **Given** a capture is `Capturing` for a Pod, **When** the opt-out annotation is added to that Pod before the archive is written, **Then** the capture is refused with reason `PolicyNever` and no archive is written (see Assumptions).

---

### User Story 4 - Bring-your-own registry with self-diagnosing status (Priority: P2)

A team lead creates a namespace store that points at the team's own registry project. The store reports whether it is usable. When it is not, the status says exactly what failed (which URL, which HTTP status, and the start of the registry's own response), so the team can fix it without a support ticket.

**Why this priority**: Teams pay for their own storage and need to keep checkpoints out of the shared store. Most support load on existing integrations is connectivity and authentication errors that the customer can fix once they can see the cause.

**Independent Test**: Create a store with deliberately wrong credentials. Verify the store reports not-ready with a reason and a message containing the failed URL, the status and the response excerpt. Fix the credentials and verify the store becomes ready within the probe interval, with no operator action.

**Acceptance Scenarios**:

1. **Given** a namespace store with credentials the registry rejects, **When** the store is created, **Then** within one minute its `Ready` condition is `False` with reason `AuthFailed`, and the message contains the URL that failed, the HTTP status and up to the first 1 KiB of the response body.
2. **Given** a failing store, **When** the team replaces the credentials Secret with a valid one, **Then** within the probe interval (60 seconds) the store reports `Ready=True` without any change to the store object.
3. **Given** a store whose registry answers with a redirect to a regional host, **When** it is probed, **Then** the redirect is followed and the store can become ready.
4. **Given** a store whose registry is unreachable, **When** it is probed, **Then** the probe fails within 10 seconds and the reason distinguishes an unreachable host from a rejected credential.
5. **Given** a checkpoint that names a store in another namespace, **When** it is created, **Then** it is rejected: a checkpoint may only use a store in its own namespace or the cluster default store.

---

### User Story 5 - Migrate a preemptible workload on spot reclaim (Priority: P2)

When a node is about to be reclaimed, the workload controller takes a migration-purpose checkpoint of the training process, stops the container after the archive is stored, evicts the Pod, and the replacement Pod restores from the checkpoint on another node.

**Why this priority**: Recovering lost training time is the largest measured benefit in the motivation (thousands of GPU-hours per month), but it depends on capture, restore and stores already working.

**Independent Test**: Run a long-lived process in a Job that opts into migration. Simulate a node reclaim. Verify a migration checkpoint is taken, the container stops only after the archive is stored, and the replacement Pod restores on a different node and continues from the captured state.

**Acceptance Scenarios**:

1. **Given** a Job that has opted into migration on reclaim, **When** its node receives a termination notice, **Then** a migration-purpose checkpoint is created for the trainer container, and the Pod is evicted only after the archive is stored.
2. **Given** a Job that has not opted in, **When** its node receives a termination notice, **Then** no checkpoint is taken and the Pod follows the normal eviction path.
3. **Given** a migration checkpoint, **When** the archive is stored, **Then** the original container stops, and the checkpoint is not deleted by the non-forensic TTL until the replacement Pod has had time to restore from it (see Assumptions).

---

### User Story 6 - Preserve forensic captures for the retention period (Priority: P2)

A security responder freezes the exact state of a suspected container in any namespace, without node access. The capture is kept for the retention period the team sets, cannot be removed early, and can be downloaded by the responder's analysis team.

**Why this priority**: The payments processor needs this for investigations, and its current median time to a preserved image is 52 minutes, nearly all of it waiting on node access.

**Independent Test**: As a responder with no node access, create a forensic checkpoint with a 400-day retention. Verify the capture is stored, cannot be deleted before its retention date, and that the archive can be downloaded and verified against its digest.

**Acceptance Scenarios**:

1. **Given** a responder with the security-responder role, **When** they create a forensic checkpoint in a namespace they do not own, **Then** the checkpoint is created in the Pod's namespace and captured.
2. **Given** a forensic checkpoint without an explicit retention, **When** it completes, **Then** its retention ends 90 days after capture time.
3. **Given** a forensic checkpoint within its retention period, **When** someone tries to delete it, **Then** the deletion is held and the object remains until the retention date has passed.
4. **Given** a forensic checkpoint, **When** a responder extends its retention, **Then** the extension is accepted; shortening it below the time already set is rejected.
5. **Given** a forensic checkpoint, **When** it is captured, **Then** its archive is not modified by any later process, and its digest is unchanged.

---

### User Story 7 - Import an archive created elsewhere (Priority: P3)

A research team produces a warm checkpoint in its CI pipeline with a standard CRI tool, pushes it to its registry, and registers it in the cluster by reference. The cluster reads the archive's metadata and marks the checkpoint `Completed` without capturing anything. It can then be restored like any other checkpoint.

**Why this priority**: Valuable for cross-cluster promotion, but not required for the first end-to-end flow.

**Independent Test**: Push an archive produced outside the cluster to a namespace store. Create an import checkpoint that references it. Verify it reaches `Completed` with its summary filled in, and restore a Pod from it.

**Acceptance Scenarios**:

1. **Given** an archive in a store that the cluster can read, **When** an import checkpoint names it, **Then** the checkpoint reaches `Completed` with the archive's digest, size and summary, and no capture takes place.
2. **Given** an import reference that does not exist or cannot be read, **When** the import is processed, **Then** the checkpoint is `Failed` with a message naming the reference and the reason.
3. **Given** an archive that is not a container checkpoint, **When** it is imported, **Then** the import fails with a message stating that the artifact is not a checkpoint archive.

---

### User Story 8 - Download an archive through the API (Priority: P3)

A viewer or responder downloads a checkpoint archive through the cluster API rather than by logging into a node or a registry, and the download is verified against the recorded digest.

**Why this priority**: Replaces node-level file copies. Users can already use a registry client for the same result, so this is convenience for the common case.

**Independent Test**: Download a completed checkpoint's archive with the command-line tool and verify the digest check passes. Modify the downloaded file and verify the digest check fails.

**Acceptance Scenarios**:

1. **Given** a user with `get` on the archive of a checkpoint, **When** they download it, **Then** the archive streams through the API and the local digest equals the recorded digest.
2. **Given** a user without `get` on the archive, **When** they request it, **Then** the request is refused.
3. **Given** a corrupted or altered download, **When** the digest is verified, **Then** the tool reports a mismatch and does not report success.

---

### Edge Cases

- A checkpoint is deleted while its archive is being pushed to a store: the capture stops, no partial archive is left referenced, and the deletion completes.
- A checkpoint is deleted after completion: its archive is deleted from the store. If the store is unreachable at that time, the checkpoint stays in a deleting state and is retried, and the user sees the reason.
- A store is deleted while checkpoints still reference it: those checkpoints keep their recorded archive reference and remain restorable if the store's registry still holds the data; new captures into that store are refused.
- A node is lost during a capture: the checkpoint moves to `Failed` with reason `NodeLost` and can be retried by creating a new checkpoint.
- A Pod is deleted or restarted during a capture: the capture fails with reason `PodGone` or `ContainerRestarted`; the Pod is not left blocked.
- The archive exceeds the configured maximum size: the capture fails before upload with a message giving the size and the limit.
- A restore Pod is created while the referenced checkpoint is deleted: the Pod stays in `CheckpointNotReady` and is not started cold.
- A restore names a checkpoint whose archive was captured by a different runtime version than the node's: the container fails with `RestoreFailed` and a message naming both versions.
- Two identical restoring Pods land on the same node: the archive is downloaded once and reused.
- The registry returns a `401` with a token endpoint that also rejects the credentials: the store message includes both URLs and both statuses.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: The system MUST let a user create a checkpoint of a named container in a named Pod in the same namespace as the checkpoint object.
- **FR-002**: The system MUST accept a capture only when the Pod is `Running` and the named container exists among the Pod's regular, init or ephemeral containers.
- **FR-003**: Captures MUST be non-disruptive by default: the container keeps running and its process state is unchanged after capture.
- **FR-004**: A capture with purpose `Migration` MUST stop the container after the archive is stored, so the Pod can be evicted.
- **FR-005**: A Pod carrying the annotation `checkpoint.k8s.io/policy: Never` MUST NOT be captured for any purpose and by any requester, including workload controllers and security responders. The capture MUST fail with reason `PolicyNever`, and no archive may be written to any store or to the node.
- **FR-006**: Only one capture per container may be in progress at a time; further requests for that container MUST wait in `Pending` until the current one finishes.
- **FR-007**: A capture MUST NOT be accepted for a checkpoint naming a store that the checkpoint's namespace is not allowed to use (see FR-021).
- **FR-008**: A capture MUST record the node, capture time, archive reference, digest, size, and a summary (container image, runtime version, process count) on the checkpoint status.

**Import**

- **FR-009**: The system MUST let a user register an existing archive by reference from a store they can use. An import MUST NOT capture anything.
- **FR-010**: An import MUST accept any archive produced by a container runtime that implements the standard CRI checkpoint operation (containerd 2.0 or later, CRI-O 1.25 or later), whether produced by this cluster or not.
- **FR-011**: An import MUST fail with a message naming the reference and reason when the artifact is missing, unreadable, or not a checkpoint archive.

**Stores**

- **FR-012**: A namespace administrator MUST be able to create, update and delete stores in their own namespace. Cluster operators alone MUST be able to manage cluster-wide default stores.
- **FR-013**: Exactly one cluster-wide store may be marked as default at any time.
- **FR-014**: Pushes and pulls to a namespace store MUST use the credentials held in that namespace's referenced Secret. Tenants MUST NOT have to handle default-store credentials.
- **FR-015**: The system MUST probe each store when it is created and then every 60 seconds. The probe checks the registry's base endpoint, follows the standard token flow when challenged, and then checks that the store's repository is writable.
- **FR-016**: The probe MUST follow redirects and MUST time out after 10 seconds.
- **FR-017**: The store's `Ready` condition MUST report the probe result. On failure it MUST give the reason (`AuthFailed`, `Unreachable`, `TLSError`, `NotWritable`, or equivalent), the URL that failed, the HTTP status, and up to the first 1 KiB of the response body.
- **FR-018**: A store MUST return to `Ready=True` after a fix (for example, a replaced Secret) without any change to the store object, within one probe interval.
- **FR-019**: A checkpoint MAY reference a store in its own namespace or the default cluster store. Any other reference MUST be rejected.
- **FR-020**: A store's `caBundle`, when provided, MUST be used for its probes and transfers; when empty, the system's trusted roots MUST be used.

**Retention, lifecycle and deletion**

- **FR-021**: Non-forensic checkpoints MUST be removed automatically after a configured time after completion (default 7 days).
- **FR-022**: Forensic checkpoints MUST carry a retention date (default 90 days after capture; the requester may set another value). While the retention date has not passed, the checkpoint MUST NOT be deletable.
- **FR-023**: After the retention date has passed, a forensic checkpoint MUST become deletable in the normal way.
- **FR-024**: Deleting a checkpoint MUST delete its archive from its store. The checkpoint MUST NOT disappear while its archive deletion is still failing; it MUST report the failure.
- **FR-025**: After creation, a checkpoint's specification MUST be immutable except for its automatic-removal time and its retention date. A retention date MUST NOT be shortened below a value already recorded.
- **FR-026**: Each checkpoint's archive MUST NOT be altered after it is stored; its digest MUST remain the same for the life of the checkpoint.

**Restore**

- **FR-027**: A container MAY name a checkpoint to restore from, and the checkpoint MAY be in a different namespace than the Pod. The field MUST be accepted in Pod templates so that controllers can create many Pods from one checkpoint.
- **FR-028**: A container that names a checkpoint MUST start from that checkpoint's archive instead of the image's entrypoint. The image MUST still be specified; it provides the root filesystem base.
- **FR-029**: A restoring container whose checkpoint is not `Completed` MUST wait in `ContainerCreating` with reason `CheckpointNotReady`; it MUST NOT start cold.
- **FR-030**: Whoever is allowed to create a Pod MAY restore any checkpoint it names, in any namespace, under the same rule that applies to image references. No additional admission check is added for restore (see Assumptions for the consequence and the sign-off required).
- **FR-031**: A restored container MUST run with the process identity and runtime settings recorded in the archive: user and groups, capabilities, seccomp and AppArmor profiles, and mounts. A differing security context on the restoring container MUST NOT reject the Pod; it MUST produce a `RestoreSettingsDiffer` event on the Pod.
- **FR-032**: Environment variables, volumes and the service account token of a restored container MUST come from the restoring Pod's specification.
- **FR-033**: If a restore fails for any reason (runtime mismatch, missing plugin, corrupt archive), the container MUST fail with reason `RestoreFailed` with a message naming the cause. The system MUST NOT silently start the container cold.
- **FR-034**: An archive fetched for restore MUST be cached on the node by digest, so that multiple restores on the same node fetch it once.

**Download**

- **FR-035**: The system MUST let a user with `get` on a checkpoint's archive download that archive through the cluster API. The API MUST stream the archive; it MUST NOT require node access.
- **FR-036**: The command-line tool MUST verify a downloaded archive against its recorded digest and MUST report failure on mismatch.

**Access control**

- **FR-037**: Users with `view` in a namespace MUST be able to see checkpoints and stores in it, and to download archives, but MUST NOT create, change or delete anything.
- **FR-038**: Users with `edit` in a namespace MUST be able to create, change and delete checkpoints, and read archives, in that namespace. They MUST NOT be able to create or change stores.
- **FR-039**: Users with `admin` in a namespace MUST be able to manage that namespace's stores as well.
- **FR-040**: A dedicated security-responder role MUST let its holder create, read, list, watch and update checkpoints in all namespaces, read archives in all namespaces, and read Pods in all namespaces. It MUST NOT grant node access or any cluster-admin capability.
- **FR-041**: No role introduced by this feature MUST grant access to node-level operations, privileged DaemonSets or node checkpoint endpoints.

**Feature gating & configuration**

- **FR-042**: The feature MUST be off by default behind an Alpha feature gate. With the gate off, none of the new objects, fields or behaviors are available, and the existing node-level checkpoint endpoint is unchanged.
- **FR-043**: Operators MUST be able to configure the probe interval, the default automatic-removal time, the default forensic retention, and the maximum archive size.

**Observability**

- **FR-044**: The system MUST record events on each checkpoint for capture, upload, import, capture failure and archive deletion, and events on restoring Pods for restore, restore failure and settings differences.
- **FR-045**: The system MUST expose counts and durations for captures, restores and store probes, labelled by purpose or result, so operators can alert on failure rates.
- **FR-046**: Create, update and delete of all new objects, and reads of archives, MUST appear in the cluster's audit trail.

### Key Entities

- **Container Checkpoint**: A captured or imported container state. Belongs to the namespace of the Pod it captured. Holds the source (a Pod container or an import reference), the purpose (Diagnostic, Migration or Forensic), the store, lifetime settings, and status (phase, node, capture time, archive reference, digest, size, summary, conditions).
- **Checkpoint Store**: A namespace-scoped destination for archives: an OCI registry endpoint, a repository within it, a credentials reference, an optional trust bundle, and a readiness status with a diagnostic message.
- **Cluster Checkpoint Store**: A cluster-wide store created by operators. Exactly one may be the default. Used when a checkpoint names no store.
- **Restore Reference**: A container's optional pointer to a checkpoint by name and optional namespace, used at Pod creation.
- **Archive**: The runtime's checkpoint output stored as a single artifact: process state, root filesystem changes, the container's runtime configuration at capture time, and the container log. Stored without modification and identified by digest.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with edit rights and no node access can capture a running container and see it `Completed` with a verifiable digest, in under 2 minutes for an archive of up to 5 GiB.
- **SC-002**: A Pod that restores from a completed checkpoint serves its first request in no more than 20 seconds for a warmed JVM-class workload, compared with a cold start that takes several minutes for the same workload (design-partner target: 14 seconds from restore).
- **SC-003**: Cross-namespace restore works for 100% of tested combinations of source namespace and restoring namespace that the restoring user is allowed to create Pods in.
- **SC-004**: 100% of capture attempts against Pods marked as opt-out fail, across all requester types tested (developer, responder, controller).
- **SC-005**: A store with wrong credentials reports a failure reason and a message containing the failing URL and HTTP status within 60 seconds of creation, and becomes ready within one probe interval after the credentials are fixed.
- **SC-006**: A team that reads the store's status message can identify the failure category (credentials, unreachable host, certificate, or not writable) without contacting the cluster operator, in at least 90% of tested failure cases.
- **SC-007**: Forensic captures taken by a responder with no node access are preserved for the full retention period in 100% of tested cases, and a deletion attempt during retention is refused.
- **SC-008**: Every archive downloaded through the API matches its recorded digest, and every tampered download is detected.
- **SC-009**: No role or permission added by this feature grants node-level access, in a review of all new roles against the existing node-access permissions.
- **SC-010**: With the feature gate off, the existing node-level checkpoint behavior and all existing Pod behavior are unchanged, verified by the existing test suite passing.

## Assumptions

- **Feature status**: This is an Alpha feature behind a gate, off by default. It is not a GA commitment, and breaking changes between Alpha releases are acceptable.
- **Users and roles**: The role model in the PRD is used as written: `view`, `edit`, `admin` aggregation, plus a dedicated security-responder role. The responder role is a cluster-wide grant bound by cluster operators.
- **Migration policy**: The PRD says migration captures bypass the workload's opt-out (FR-5), but it also says the opt-out covers captures "by any controller" (G5). These conflict. **Decision:** the opt-out is absolute, and migration captures are refused for opt-out Pods. Consequently the Job migration path falls back to normal eviction for those Pods. Sig-node and the payments design partner should confirm this.
- **Restore authorization and cross-namespace reads**: Restore follows the PRD: no admission check on the checkpoint's namespace (FR-030). Because checkpoints can contain process memory and secrets, a user who can create a Pod in namespace B could restore a checkpoint from namespace A that they cannot read directly. **Decision:** the spec follows the PRD for Alpha, and the risk is recorded here for sig-auth review before beta. Hardening options (requiring the creator to hold `get` on the referenced checkpoint, or an operator-level opt-in per namespace) are deferred to that review.
- **Opt-out annotation strength**: The opt-out is an annotation on the Pod. Anyone who can change the Pod can remove it. **Decision:** the annotation is enforced as written, and the spec does not add a stronger control for Alpha. Teams that need a hard guarantee must restrict who can edit those Pods through their own RBAC. The PRD's QSA requirement needs this confirmed before it is relied on.
- **Opt-out re-check during capture**: If the annotation is added while a capture is in progress, the capture is refused before the archive is written to any store. Completed captures are not deleted when the annotation is later added.
- **Migration retention**: Migration checkpoints are removed by the normal automatic-removal time (default 7 days) after completion. A restore that starts later than that will find the checkpoint gone and will wait in `CheckpointNotReady`. The default is kept for Alpha; the Job controller should set a longer lifetime if needed.
- **Job preemption hook is opt-in**: The PRD's open question 2 is resolved as opt-in per Job, not default-on. Opting in is a Job-level setting. Default-on behavior for Jobs with failure policies can be revisited after Alpha data.
- **TCP connection state is not captured in Alpha**: Open question 3 is resolved by leaving established TCP connection preservation out of Alpha. Restored processes with live sockets may need to reconnect; the restore documentation must say so.
- **Archive download resumption is not in Alpha**: Open question 1 is resolved by using the standard download path with digest verification and no partial-resume support. Very large downloads may use a registry client directly, which the store makes possible.
- **Naming**: The name `ContainerCheckpoint` is kept as approved in the PRD. Collision with the kubelet's internal checkpoint manager is an implementation concern and does not change the public name.
- **Archive limits**: The maximum archive size defaults to 64 GiB, configurable by operators.
- **Store trust**: Stores use the system's trusted roots unless a bundle is provided. Private-network registries must be reachable from the control plane for store probes and from nodes for captures and restores.
- **Default store**: The cluster default store is configured by the operator, and the operator provides the credentials nodes and the API server need for it. Tenants never see those credentials.
- **Encryption**: Archives are stored as ordinary artifacts without additional encryption by this feature; encryption at rest is the registry's responsibility (PRD non-goal N4).
- **Volumes**: Volume contents (persistent volumes and disk-backed `emptyDir`) are not captured; restored Pods reattach or recreate their volumes as normal (non-goal N2).
- **No cross-cluster store sharing**: Moving checkpoints between clusters uses import, not shared stores (non-goal N3).
- **Zero-downtime live migration** is out of scope (non-goal N1). Restore always creates a new Pod.
- **GPU device memory** is captured only to the extent the runtime and its plugins already support (non-goal N5).
- **Existing endpoint**: The node-level checkpoint endpoint and its authorization are unchanged.
- **Schedule**: The PRD milestones are planning inputs and are not part of this specification.

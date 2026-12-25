# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`). Turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access. Target: Alpha in v1.39, feature gate `ContainerCheckpointAPI`, off by default."

References of the form "PRD FR-n / Gn / §n" point to the source PRD. Where this specification departs from the PRD, the departure and its reason are listed under [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container without node access (Priority: P1)

A namespace developer asks for a checkpoint of a container in their own namespace. The container keeps running, the archive lands in the cluster's default store, and the developer follows progress and downloads the archive through the Kubernetes API.

**Why this priority**: Everything else consumes a checkpoint. On its own it already replaces "find a cluster admin with SSH".

**Independent Test**: With a default store configured, a user with only `edit` in one namespace captures a running container, sees `Completed`, and downloads an archive whose digest matches the reported one.

**Acceptance Scenarios**:

1. **Given** a `Running` Pod and a ready default store, **When** a developer creates a checkpoint naming the Pod and container, **Then** it reaches `Completed` with node, capture time, digest, size and summary recorded, and the container is still running.
2. **Given** a completed checkpoint, **When** the developer downloads it, **Then** the file's digest matches the recorded digest; on a mismatch the command fails and leaves no file that looks complete.
3. **Given** a Pod that is not `Running`, or a container name that does not exist in it, **When** a checkpoint is requested, **Then** it becomes `Failed` with a reason naming the problem.
4. **Given** a capture in progress for a container, **When** a second is requested for it, **Then** the second waits in `Pending` and starts when the first finishes.
5. **Given** a user with only `view`, **When** they read checkpoints, **Then** they see metadata and status, and **When** they try to download an archive, **Then** they are refused.
6. **Given** a capture that fails after the archive was written on the node, **When** it is marked `Failed`, **Then** no archive remains on the node.

---

### User Story 2 - Opted-out workloads are never captured (Priority: P1)

A key-management team marks its Pods `checkpoint.k8s.io/policy: Never`. No capture through this feature succeeds, whoever asks and whatever the purpose.

**Why this priority**: Shipping capture without a dependable opt-out would put key material at risk. It is a compliance hard line for Meridian and must arrive together with Story 1.

**Independent Test**: Annotate a Pod and request `Diagnostic`, `Migration` and `Forensic` captures as developer, responder, Job controller and cluster operator. All fail with `PolicyNever`, and nothing appears on the node or in any store.

**Acceptance Scenarios**:

1. **Given** a Pod with policy `Never`, **When** any requester asks for a capture of any purpose, including `Migration`, **Then** it fails with `PolicyNever` and nothing is written.
2. **Given** a Pod with policy `Never`, **When** anyone tries to remove or change the annotation on that Pod, **Then** the change is rejected.
3. **Given** a checkpoint already in `Pending` or `Capturing`, **When** the Pod gains policy `Never` before the runtime is asked to capture, **Then** the capture fails with `PolicyNever`.
4. **Given** a preempted Job whose Pod has policy `Never`, **When** the preemption hook runs, **Then** no capture is made, eviction proceeds, and the replacement starts cold.

---

### User Story 3 - Restore a warmed workload, including across namespaces (Priority: P1)

A developer checkpoints a warmed match server in `match-staging` and allows `match-prod` to restore it. The release pipeline sets `restoreFrom` in the production Deployment's template, and each replica resumes from the checkpoint.

**Why this priority**: Restore is the reason Talon and Corvid want the feature. The cross-namespace path carries the most risk, so its rules must be right from the first release.

**Independent Test**: Restore a checkpoint in its own namespace; then restore it from a second namespace before and after the source namespace allows it.

**Acceptance Scenarios**:

1. **Given** a completed checkpoint, **When** a Pod in the same namespace references it, **Then** the container resumes with its captured process tree and memory, and a `Restored` event is recorded.
2. **Given** a checkpoint in `match-staging` that allows `match-prod`, **When** a Deployment in `match-prod` with 40 replicas references it, **Then** every replica restores from it, with no further permission needed by the workload controllers.
3. **Given** a checkpoint that does not allow namespace `other`, **When** a Pod in `other` references it, **Then** the container does not start, no archive data is delivered for it, and the reported reason is the same as for a checkpoint that does not exist.
4. **Given** a checkpoint whose recorded settings exceed what the restoring Pod's spec permits (for example privileged, additional capabilities, a different user, or a host mount), **When** the Pod is started, **Then** the restore is refused before any restored process runs and the event names the differing settings.
5. **Given** a checkpoint that is not `Completed`, **When** a Pod references it, **Then** the Pod stays in `ContainerCreating` with reason `CheckpointNotReady` and proceeds once the checkpoint completes.
6. **Given** an incompatible runtime or missing plugin, **When** restore is attempted, **Then** the container fails with `RestoreFailed` and is never cold-started.

---

### User Story 4 - Preserve forensic evidence (Priority: P2)

A security responder without node access captures a suspect container and sets a 400-day retention. Until then nobody in the affected namespace can delete, shorten or alter the evidence.

**Why this priority**: It cuts Meridian's 52-minute median to minutes. It builds on capture, and its value rests on tamper resistance against insiders in the affected namespace.

**Independent Test**: As a responder, take a forensic capture; as that namespace's admin, try to delete it, shorten the hold, remove the finalizer, and delete the archive through another checkpoint object. All fail and the archive's digest is unchanged.

**Acceptance Scenarios**:

1. **Given** a responder bound to `checkpoint-responder`, **When** they run `kubectl checkpoint payments-api-6f8-qwz -c api -n payments --forensic --retain 400d`, **Then** a forensic checkpoint is stored in the cluster default store with a hold ending 400 days after capture, and the responder can download it.
2. **Given** an active hold, **When** a namespace developer or admin deletes the checkpoint, changes its `retainUntil` or removes its finalizer, **Then** the request is refused and the archive is unaffected.
3. **Given** an active hold, **When** a responder extends it, **Then** the later date applies; **When** a responder tries to shorten it, **Then** the request is refused.
4. **Given** a forensic request that names a namespace store, **When** it is submitted, **Then** it is rejected with an explanation that forensic captures use the cluster default store.
5. **Given** a responder without other permissions, **When** they request a `Migration` or `Diagnostic` capture, **Then** it is refused.
6. **Given** a hold whose date has passed, **When** the object is deleted, **Then** object and archive are removed normally.

---

### User Story 5 - Bring your own registry with self-service diagnosis (Priority: P2)

A team lead points a `CheckpointStore` at the team's registry. Within a minute its status says whether it works and, if not, which step failed and what the registry said.

**Why this priority**: Corvid and Larkspur need team-owned storage. Without good diagnosis it becomes another ticket queue.

**Independent Test**: Create stores with a wrong password, an untrusted certificate, an unreachable host, an endpoint that answers with a login page, and correct settings. Each yields a distinct and sufficient explanation, and the last becomes ready.

**Acceptance Scenarios**:

1. **Given** rejected credentials, **When** the store is probed, **Then** it shows `Ready=False`, reason `AuthFailed`, with the failing URL, the HTTP status and the registry's own error code and message.
2. **Given** a corrected credential, **When** the next probe runs, **Then** it shows `Ready=True` without any other change.
3. **Given** an endpoint that returns a web page rather than a registry response, **When** it is probed, **Then** the message says so and suggests a login page or proxy, without reproducing the page.
4. **Given** an endpoint, redirect or token URL that resolves to a loopback, link-local, instance-metadata or cluster-internal address, **When** it is probed, **Then** no request is sent there, the reason is `EndpointNotAllowed`, and nothing from that address appears in status.
5. **Given** a user without write access to stores, **When** they try to create or change one, **Then** they are refused.

---

### User Story 6 - Move a preempted Job to another node (Priority: P3)

A training Job opts in to checkpointing on preemption. When its Pod is to be evicted, the trainer is checkpointed, stopped after upload, and the replacement Pod resumes on another node.

**Why this priority**: Large saving for Corvid, but it depends on Stories 1 and 3 and on integration with the Job controller.

**Independent Test**: Run an opted-in Job, trigger a preemption, and verify that the replacement resumes from the captured progress.

**Acceptance Scenarios**:

1. **Given** an opted-in Job, **When** its Pod is preempted, **Then** a `Migration` checkpoint is taken, the container is stopped after upload and not restarted in place, and the replacement for the same work item restores from it.
2. **Given** a capture that fails or does not finish in time, **When** the node is reclaimed, **Then** eviction is not blocked and the replacement starts cold, with an event saying why.
3. **Given** a Job that has not opted in, **When** its Pod is preempted, **Then** behaviour is unchanged.

---

### User Story 7 - Import an existing archive (Priority: P3)

A research team pushes a checkpoint built in CI to its registry, registers it with an import, and restores it in an inference Deployment.

**Why this priority**: Corvid's cross-cluster workflow. It needs stores and restore first.

**Independent Test**: Import a runtime-produced archive from a namespace store and restore it; then try imports that point outside the store.

**Acceptance Scenarios**:

1. **Given** a valid archive in a team's store, **When** it is imported by digest, **Then** the checkpoint becomes `Completed`, marked as imported, with digest, size and summary filled.
2. **Given** a reference outside the named store's endpoint and repository, or in another namespace's part of the default store, **When** it is imported, **Then** it fails with `ReferenceNotAllowed` and nothing is fetched.
3. **Given** an imported archive recorded as privileged, **When** a Pod without privilege restores it, **Then** the restore is refused as in Story 3, scenario 4.
4. **Given** an imported checkpoint, **When** it is deleted or expires, **Then** the object is removed and the artifact stays in the registry.

### Edge Cases

- **Pod replaced under the same name**: the capture is tied to the Pod instance found when the request was accepted. If that instance is gone, it fails with `PodNotFound` rather than capturing the newcomer.
- **Node lost or kubelet restarted mid-capture**: the checkpoint does not stay in `Capturing` or `Uploading` forever; it fails with a reason after the capture deadline, and leftover local files are removed when the kubelet returns.
- **No default store**: requests that depend on one fail with `StoreNotConfigured`.
- **Archive over the maximum size, or too little node disk**: the capture fails with a specific reason, partial files are removed, and the container keeps running.
- **Several objects refer to the same archive**: deleting one never removes an archive another still needs, least of all one under a forensic hold.
- **Checkpoint deleted or expired while a workload template still refers to it**: running containers are unaffected; new replicas do not start and report the checkpoint as unavailable. Teams must extend the lifetime of checkpoints that production depends on.
- **Cross-namespace permission withdrawn**: later restores and restarts are refused, including on nodes that hold a cached copy. Running containers are not stopped.
- **Restored container exits**: a restart under the Pod's restart policy restores from the checkpoint again; it never cold-starts.
- **Restore on a node or kubelet that does not support it**: the Pod is not started there. It must never be silently cold-started.
- **Store deleted or credentials revoked while checkpoints exist**: restore, download and deletion report the store problem.
- **Namespace deleted during a forensic hold**: namespace deletion waits, with a visible reason, until the hold ends or a cluster operator releases it.
- **Unrecognised opt-out value** (for example `never`): treated as `Never`, because a typo must not expose the workload.
- **Many replicas from one checkpoint**: all begin with identical memory, including random-number state, session keys and generated identifiers. Documentation must warn about this.
- **Malicious or malformed archive**: rejected with a specific reason. It must not write outside its own area, exhaust node or control-plane resources, or place unbounded or control characters into status or events.

## Requirements *(mandatory)*

### Functional Requirements

#### Capture

- **FR-001**: Users MUST be able to create a namespaced `ContainerCheckpoint` that captures one named container (regular, init or ephemeral) of a `Running` Pod in the same namespace. A Pod in another namespace cannot be named. *(PRD FR-1)*
- **FR-002**: The system MUST tie each capture to the specific Pod instance and its node at acceptance, and the node MUST confirm that this instance runs there before capturing.
- **FR-003**: Checkpoints MUST report a phase (`Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`), and on failure a machine-readable reason and an actionable message. *(PRD FR-2)*
- **FR-004**: `Diagnostic` and `Forensic` captures MUST leave the container running. `Migration` captures MUST stop it only after a successful upload, and it MUST NOT then be restarted in place. If capture or upload fails, the container keeps running. *(PRD FR-3)*
- **FR-005**: At most one capture per container may be in flight; others wait in `Pending`. *(PRD FR-6)*
- **FR-006**: The system MUST fail captures that exceed the configured maximum archive size (default 64 GiB) or the capture deadline (default 30 minutes).
- **FR-007**: Archives on a node MUST be readable only by the node's privileged components, and MUST be removed after upload, after failure, and after a kubelet restart that interrupted the capture. Files made by the existing node endpoint MUST NOT be touched.
- **FR-008**: Mirror (static) Pods MUST NOT be capturable through this API. The capture fails with `StaticPodNotSupported`.

#### Opt-out

- **FR-009**: A capture of a Pod with `checkpoint.k8s.io/policy: Never` MUST fail with `PolicyNever` for every requester and every purpose, `Migration` included, and nothing may be written to the node or a store. *(PRD G5, FR-4; replaces FR-5's exemption)*
- **FR-010**: The policy MUST be evaluated by the control plane before a node is asked to capture and again by the node, against current Pod state, immediately before capture. If the policy cannot be determined, the capture MUST NOT proceed.
- **FR-011**: The policy MAY be added to an existing Pod but MUST NOT be removed or changed on it afterwards. Unrecognised values MUST be treated as `Never`.

#### Stores

- **FR-012**: Namespace admins MUST be able to manage `CheckpointStore` objects in their namespace, and cluster operators `ClusterCheckpointStore` objects, at most one of which is the default. *(PRD FR-9)*
- **FR-013**: A checkpoint MUST only use a store in its own namespace or the cluster default store.
- **FR-014**: A namespace store MUST be accessed only with the credential it references: a registry credential Secret in the same namespace. The system MUST NOT fall back to node or operator credentials for a namespace store, even when its host matches the default store's. *(PRD FR-10)*
- **FR-015**: A store's endpoint and repository MUST be immutable. Credentials and CA bundle MAY change. Store credentials MUST only be used for the store's own endpoint and repository, and for the token service that endpoint designates.
- **FR-016**: Store endpoints MUST use HTTPS with certificate verification. An endpoint containing embedded credentials MUST be rejected.
- **FR-017**: Every connection the system makes for a store — probe, token request, redirect, push, pull, import, download or delete, from any component — MUST be refused if the address actually connected to is loopback, unspecified, multicast, link-local, instance-metadata or cluster-internal (Pod, Service, node and control-plane addresses). This applies after name resolution and on every hop. Cluster operators MUST be able to allow specific internal destinations and to deny further ones; tenants MUST NOT. The endpoint of an operator-created `ClusterCheckpointStore` counts as allowed for that store only, so an in-cluster default store works without opening it to namespace stores; its redirects and token service remain subject to the rule.
- **FR-018**: The system MUST probe each store on creation, on change, and every 60 seconds by default, following the standard registry token flow, and verify push access without leaving artifacts behind. Each probe has a 10-second limit and a bounded number of redirects; credentials MUST NOT be forwarded to a different host on redirect. A slow store MUST NOT delay the probing of others. *(PRD FR-11, §7.4)*
- **FR-019**: The `Ready` condition MUST report the outcome with a distinct reason for at least: name resolution, connection, timeout, certificate, authentication, authorization, disallowed destination, not a registry, and push denied. *(PRD FR-12)*
- **FR-020**: On failure the message MUST include the failing step, its URL without query string or credentials, the HTTP status, and the error code and message when the response is a well-formed registry or token-service error. Any other body MUST be described (content type and likely cause) and MUST NOT be reproduced. Messages MUST be at most 1 KiB, free of control characters, and never contain credentials or tokens.
- **FR-021**: Every archive MUST be addressed by digest, and its digest verified by whichever component consumes it. Default-store archives MUST be kept under a path specific to the checkpoint's namespace.

#### Import

- **FR-022**: Users MUST be able to register an existing archive by digest without a capture. Archives from any runtime that supports container checkpointing, inside or outside this cluster, are accepted. *(PRD FR-7, FR-8)*
- **FR-023**: An import MUST be limited to the named store's endpoint and repository, or, for the default store, to the importing namespace's own path.
- **FR-024**: Archives, manifests and everything derived from them MUST be treated as untrusted input: size and expansion are bounded, paths are confined, and values copied into status or events are length-limited and sanitised. Imported checkpoints MUST be distinguishable from captured ones in status.

#### Restore

- **FR-025**: Users MUST be able to set `restoreFrom` on a regular container in a Pod or Pod template to start it from a `Completed` checkpoint. The field is immutable on an existing Pod and MUST be rejected on init and ephemeral containers and on static Pods. *(PRD FR-13)*
- **FR-026**: Restore within the checkpoint's own namespace needs no permission beyond creating the Pod.
- **FR-027**: Restore into another namespace MUST require that the checkpoint itself lists that namespace as allowed; the default is none. The list can be set at creation or changed later, only by someone who may both update the checkpoint and read its archive. Forensic checkpoints cannot be shared this way. *(PRD G2; replaces FR-14)*
- **FR-028**: The cross-namespace rule MUST be enforced by the control plane before a node can read the checkpoint, its store credential or its archive, and MUST be applied on every restore, cached archives included. It MUST work unchanged for Pods created by workload controllers.
- **FR-029**: A reference to a checkpoint that does not exist and to one that is not allowed MUST be indistinguishable to the restoring namespace.
- **FR-030**: A restored container MUST NOT run with anything beyond what the restoring Pod's admitted spec permits: user and groups, capabilities, privilege, privilege escalation, seccomp, AppArmor and SELinux settings, host namespaces, devices, mounts and resource limits. The archive's recorded settings describe what the process needs; they never grant it. *(replaces PRD FR-16)*
- **FR-031**: If the process cannot resume faithfully within those limits, or the two cannot be compared, the restore MUST fail before any restored process runs, with `RestoreFailed` and a `RestoreSettingsDiffer` event naming the differing settings. Differences that only narrow the permitted settings MAY proceed with the same event.
- **FR-032**: Mounts MUST come only from the restoring Pod's volumes; host paths recorded in an archive MUST NOT be mounted. A captured mount point missing from the Pod MUST fail the restore.
- **FR-033**: The container's image MUST be pulled and authorized as for any Pod, and restore MUST fail if it is not the image the checkpoint was taken from.
- **FR-034**: Volumes and the ServiceAccount token files MUST come from the restoring Pod. The resumed process keeps the environment it was captured with; the Pod's environment applies to processes started afterwards, and a difference MUST be reported in an event. *(clarifies PRD FR-17)*
- **FR-035**: A failed restore MUST surface as `RestoreFailed` and MUST NOT fall back to a cold start. Pods using `restoreFrom` MUST only run on nodes that support it; otherwise they stay pending with an explanation. *(PRD FR-18)*
- **FR-036**: Nodes MAY cache archives by digest. The cache MUST be bounded, protected as in FR-007, and cleared of archives whose checkpoint no longer exists. *(PRD FR-15)*
- **FR-037**: `restoreFrom` MUST be visible to existing admission controls so that operators can restrict it by policy.

#### Job preemption

- **FR-038**: Jobs MUST be able to opt in, for one named container, to a `Migration` checkpoint on preemption. When it succeeds, the replacement Pod for the same work item MUST restore from it. *(PRD FR-5)*
- **FR-039**: Capture on preemption is best effort: it MUST NOT prevent or delay eviction beyond the time already allowed, and any failure leads to a normal cold replacement plus an event.

#### Forensics, retention and deletion

- **FR-040**: Creating a `Forensic` checkpoint and changing its hold MUST require a dedicated permission that is included in `checkpoint-responder` and not in `view`, `edit` or `admin`. *(PRD FR-19)*
- **FR-041**: Forensic captures MUST be stored in the cluster default store and MUST be rejected if a namespace store is named.
- **FR-042**: A forensic checkpoint MUST have a hold until `retainUntil` (default: 90 days after capture). The date can be extended but never brought forward. `retainUntil` MUST be rejected on other purposes. *(PRD FR-20, FR-23)*
- **FR-043**: While a hold is active, deletion of the checkpoint and removal of its hold marker MUST be refused for every user, including namespace admins and responders, and its archive MUST NOT be deleted or replaced by the system through any path. Only a cluster operator may end a hold early, through a separate, audited permission.
- **FR-044**: Non-forensic checkpoints MUST be deleted `ttlSecondsAfterCompletion` after they complete or fail (default 7 days). *(PRD FR-21)*
- **FR-045**: Deleting a captured checkpoint MUST delete its archive, unless another checkpoint still refers to it. Deleting an imported one MUST leave the artifact in place. *(PRD FR-22)*
- **FR-046**: Archive deletion MUST be retried on failure and the problem reported on the object. After one hour the object is released, with an event and log entry identifying the leftover archive. This release never applies to an active hold.
- **FR-047**: A checkpoint's spec MUST be immutable except for `ttlSecondsAfterCompletion`, `retainUntil` (per FR-042) and the allowed-namespace list (per FR-027). *(PRD FR-23)*

#### Download and command line

- **FR-048**: Users with archive permission MUST be able to stream an archive through the Kubernetes API, without direct store or node access. Concurrent downloads MUST be limited so that they cannot starve other API traffic. *(PRD FR-24)*
- **FR-049**: `kubectl checkpoint` MUST support capture, `--forensic`, `--retain`, `--migrate` and `download`. Download MUST verify the digest, create the file readable only by its owner, and fail without leaving a complete-looking file on mismatch or interruption. *(PRD FR-25)*

#### Permissions

- **FR-050**: Default roles MUST grant the following. Users MUST NOT be able to write checkpoint or store status. *(changes PRD §8)*

  | Role | Checkpoints | Archive download | Namespace stores |
  |------|-------------|------------------|------------------|
  | `view` | read | none | read |
  | `edit` | read and write; no forensic operations | yes | read |
  | `admin` | read and write; no forensic operations | yes | read and write |
  | `checkpoint-responder` (all namespaces) | read; create and extend `Forensic` only | yes | none |

- **FR-051**: Only cluster operators may write `ClusterCheckpointStore` objects. The credential Secret these reference is named with an explicit namespace and is never exposed to tenants.
- **FR-052**: A node MUST only be able to read checkpoints and store credentials needed for captures assigned to it or for permitted restores by Pods bound to it, and to update status only for captures assigned to it. Only the control plane assigns captures to nodes.
- **FR-053**: The existing `nodes/checkpoint` endpoint and its authorization MUST remain unchanged. *(PRD §9)*

#### Rollout and observability

- **FR-054**: The feature MUST be controlled by the `ContainerCheckpointAPI` gate, off by default, and require `ContainerCheckpoint`. With the gate off, new `restoreFrom` values are not persisted, existing ones are preserved, and existing Pods are otherwise unaffected. A node MUST never cold-start a container that has `restoreFrom` set. *(PRD §9)*
- **FR-055**: Operators MUST be able to configure probe interval, default lifetime, default forensic retention, maximum archive size, capture deadline, allowed and denied store destinations, and whether a node supports capture and restore.
- **FR-056**: The system MUST expose the metrics and events in PRD §10. Metric labels MUST NOT contain tenant-supplied values. Logs, events and metrics MUST NOT contain archive contents, environment values or credentials.
- **FR-057**: Audit records MUST identify who created, changed, shared or deleted a checkpoint, downloaded an archive, or ended a hold early.
- **FR-058**: User documentation MUST state that an archive holds everything in the container's memory, including secrets; that sharing one with a namespace shares those secrets; that `checkpoint-responder` is a highly privileged binding; and that opted-out Pods remain reachable by cluster administrators through the existing node endpoint.

### Key Entities *(include if feature involves data)*

- **ContainerCheckpoint**: One captured or imported container state in a namespace. Has a source (Pod and container, or import reference), purpose, store, lifetime or hold, namespaces allowed to restore it, and a status with phase, node, Pod instance, capture time, archive location, digest, size and summary.
- **Archive**: The runtime's checkpoint output, stored as one OCI artifact and identified by digest. Holds process memory, open files, root filesystem changes, recorded runtime settings and the container log. As sensitive as every secret the container could read.
- **CheckpointStore**: A team-owned registry location in a namespace, with endpoint, repository, credential reference, optional CA bundle and readiness. Used by checkpoints in the same namespace.
- **ClusterCheckpointStore**: The operator-owned equivalent; at most one is the default. The only location for forensic archives.
- **Restore reference (`restoreFrom`)**: Links a container in a Pod or Pod template to a checkpoint by name and, optionally, namespace.
- **Checkpoint policy**: A Pod-level opt-out that applies for the life of the Pod once set.
- **Forensic hold**: The period during which a forensic checkpoint and its archive cannot be removed or changed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with ordinary namespace permissions can capture a container and obtain the archive in a single sitting, with zero steps requiring a cluster administrator or node access.
- **SC-002**: The median time from alert to preserved evidence falls from 52 minutes to under 5 minutes for containers whose archive is 4 GiB or smaller.
- **SC-003**: A workload that takes over 7 minutes to warm up is ready within 30 seconds at the median when restored on a node that already holds the archive, for the match-server profile (about 3 GiB).
- **SC-004**: 100% of capture attempts against opted-out workloads are refused, across every requester type and purpose, with no data written.
- **SC-005**: 100% of attempts to restore from a namespace that has not allowed it are refused, and none of the refusals reveals whether the checkpoint exists.
- **SC-006**: No restored container runs with privileges or host access beyond those its Pod was admitted with, verified for every setting listed in FR-030.
- **SC-007**: No user below cluster operator can delete, alter or shorten the retention of evidence under hold, verified for each default role.
- **SC-008**: Store misconfigurations are reported within 60 seconds of creation or of the next check, and at least 90% of participating team leads can fix seeded connectivity and authentication faults from the reported message alone.
- **SC-009**: No store configuration causes a request to a disallowed internal destination or exposes a response from one.
- **SC-010**: At least 90% of opted-in jobs whose capture and upload complete before node reclaim resume from the captured progress on another node.
- **SC-011**: One checkpoint can start 40 replicas concurrently, with every replica restored or reporting a specific failure reason.
- **SC-012**: After deletion of 1,000 captured checkpoints against a healthy store, no archives remain, and no archive still referenced elsewhere is lost.
- **SC-013**: With the feature disabled, existing workloads and the existing node-level checkpoint function behave exactly as before.

## Assumptions

### Departures from the PRD

These PRD statements conflict with the PRD's own goals or with existing Kubernetes security boundaries. Nobody was available to decide, so the safer reading was chosen. Each needs confirmation by the PRD owners and sig-auth.

1. **`Never` also covers `Migration`** (PRD FR-5 vs G5). FR-5 exempts migration, but G5 says "not by any controller" and Meridian calls it a hard line. With the exemption, any developer could bypass the opt-out with `--migrate`. Opted-out Jobs restart cold.
2. **`view` cannot download archives** (PRD §8). The PRD compares archives to `pods/log`, but process memory contains Secrets, tokens and keys, and `view` deliberately excludes Secrets. Operators can still grant downloads to chosen viewers explicitly.
3. **Cross-namespace restore needs the source namespace's consent** (PRD FR-14). An image reference is authorized by registry credentials; a checkpoint reference would be authorized by nothing, so anyone able to create a Pod could read any other tenant's memory. The consent sits on the checkpoint, so workload controllers need no extra rights and no check of the Pod's creator is needed. Talon's pipeline gains one setting.
4. **The Pod's admitted settings are a limit, not informational** (PRD FR-16, §7.3). Admission sees only the Pod spec, so applying archive settings would let a crafted import run privileged behind a harmless-looking Pod. Faithful restore (G4) still holds when the restoring Pod declares matching settings; otherwise it fails with an explanation.
5. **Probe messages do not echo raw response bodies** (PRD FR-12). The probe runs in the control plane against tenant-chosen addresses, so echoing 1 KiB of any response would expose internal services. Registry-formatted errors are still shown, and other responses are classified, which serves Larkspur's need. FR-017 covers the destinations themselves, for all components.
6. **Holds are enforced, not advisory** (PRD FR-20, FR-23, §8). As written, any editor could shorten `retainUntil` or remove the finalizer, defeating G6. Forensic archives are kept out of team registries because the team can delete them there.
7. **The responder role is limited to forensic operations** (PRD §8). Unrestricted create would let responders stop any workload in the cluster through a `Migration` capture. They keep read and download in all namespaces.
8. **Imported artifacts are not deleted with their object** (PRD FR-22). The system did not create them and others may rely on them; the registry's owner cleans them up.
9. **The captured environment stays with the resumed process** (PRD FR-17 vs G4). A resumed process already holds its environment in memory, so it cannot be replaced. Applications that must pick up new settings need to re-read them from files.
10. **Scheduling takes node support into account** (PRD §7.3 step 2). Older nodes would ignore `restoreFrom` and cold-start, contrary to PRD FR-18.

### Resolved open questions (PRD §11)

- **Resumable downloads**: not in Alpha. An interrupted download is restarted; teams may use registry tools with their own credentials for very large archives.
- **Job preemption hook**: opt-in per Job, because it copies process memory to a store and consumes storage.
- **Established TCP connections**: not in Alpha. Applications must reconnect after a restore.
- **Naming**: `ContainerCheckpoint`, matching the existing gate and avoiding confusion with the kubelet's internal checkpoint manager.

### Other assumptions

- Users with `edit` can already execute commands in, and mount Secrets into, Pods in their namespace, so archive download there grants no new reach.
- A responder can obtain credentials held by any capturable workload. Operators bind the role accordingly and opt out system workloads whose memory would grant cluster-wide control. Static Pods are excluded outright because they commonly run the control plane.
- Opt-out applies to a Pod instance. Whoever can edit a workload template can create a new Pod without it; teams needing stronger guarantees enforce the annotation by admission policy.
- The operator supplies default-store credentials: push and pull for nodes through the existing credential provider, and a separate one with pull and delete rights for the control plane. The PRD does not say how default-store deletion is authorized; this fills the gap.
- Nodes are trusted with default-store credentials as they are for private images. A compromised node could therefore read default-store archives; operators limit this with registry permissions and immutability settings. Protection of held archives against the registry's own administrators is the registry's job.
- Team registries at private corporate addresses work unless those addresses are cluster-internal; operators can allow exceptions.
- Work done by a container between a `Migration` capture and its stop is lost and may be repeated after restore.
- Existing object-count quotas apply to the new objects. Storage-byte quotas for the default store are out of scope for Alpha.
- Linux nodes only.
- Out of scope, as in the PRD: live migration, volume contents, cross-cluster store sharing, encryption at rest, and GPU memory support beyond the runtime's.

### Dependencies

- A container runtime that supports container checkpoint and restore, can restore under caller-supplied security settings, and can fail before running a process when they are incompatible. The runtime interface in this repository offers container-level checkpoint but restore only at Pod level, so planning must settle how container-level restore is provided.
- A means of keeping a container running, or stopping it after upload, across supported runtimes; the current checkpoint request does not expose that choice.
- The existing kubelet credential provider, node authorization, node feature declaration and Job replacement mechanisms.
- API review and the KEP-2008 follow-up.

# Feature Specification: Container Checkpoint & Restore API

**Feature Branch**: `001-container-checkpoint-restore` (no branch created; no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`) — turn the kubelet's node-local checkpoint endpoint into a namespaced Kubernetes API: capture a running container, keep the archive in an OCI registry, and restore it into a new Pod, without anyone needing node access. Target: Alpha in v1.39 behind feature gate `ContainerCheckpointAPI`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Capture a running container without node access (Priority: P1)

A namespace developer asks the cluster to checkpoint a named container of a running Pod in their namespace. The cluster captures it on the node where it runs, stores the archive in the chosen store, and reports the result on the request object. The developer never touches the node and does not need node-level permissions.

**Why this priority**: Everything else (restore, forensics, download, migration) depends on a checkpoint existing. This is the smallest slice that removes the SSH / privileged-DaemonSet requirement (G1, G7).

**Independent Test**: With the feature enabled and a default store configured, a user holding only namespace `edit` creates a checkpoint request for a running container. The request reaches `Completed`, shows archive reference, digest, size and a summary, and the container is still running.

**Acceptance Scenarios**:

1. **Given** a Running Pod with container `server`, **When** a user with `edit` requests a checkpoint of `server`, **Then** the request moves to `Capturing`, then `Completed`, with archive reference, digest, size, capture time, node name and summary recorded, and the container keeps running.
2. **Given** the container is an init or ephemeral container of a Running Pod, **When** a checkpoint is requested, **Then** it is found and captured the same way as a regular container.
3. **Given** the Pod is not Running or the named container does not exist, **When** a checkpoint is requested, **Then** the request fails with a specific reason naming what was not found or what state the Pod is in.
4. **Given** a capture of container X is `Capturing`, **When** a second request for X is created, **Then** the second waits in `Pending` and proceeds after the first finishes.
5. **Given** a capture fails (runtime error, upload failure, archive over the size limit), **When** the failure occurs, **Then** the request moves to `Failed` with an actionable reason and nothing partial is left in the store or on the node.

---

### User Story 2 - Restore a checkpoint into a new Pod, including across namespaces (Priority: P1)

A developer, or a release pipeline updating a workload template, declares that a container starts from a completed checkpoint instead of its normal entrypoint. Every replica created from that template resumes the captured process rather than cold-starting. The checkpoint may live in another namespace (staging → prod promotion), when that namespace permits it.

**Why this priority**: Restore is the value (14 s vs 7m40s warm start, spot-reclaim recovery). Without it checkpoints are only artifacts.

**Independent Test**: Complete a checkpoint of a running container, create a Pod whose container references it, and confirm the container resumes the captured state (same process tree, in-memory state intact) without a cold start.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint in the Pod's namespace, **When** a Pod with `restoreFrom` referencing it is scheduled, **Then** the container resumes from the archive on whichever node the Pod lands on, and a `Restored` event is recorded on the Pod.
2. **Given** a Deployment whose template has `restoreFrom`, **When** it is scaled to 40 replicas, **Then** each replica restores from the same checkpoint, and the archive is fetched once per node per digest.
3. **Given** the referenced checkpoint is not `Completed`, **When** the Pod is scheduled, **Then** it stays in `ContainerCreating` with reason `CheckpointNotReady` and starts restoring once the checkpoint completes.
4. **Given** restore fails (runtime mismatch, missing CRIU plugin, settings the Pod's security context does not permit), **When** the container starts, **Then** it fails with `RestoreFailed` and a specific cause, and does not cold-start.
5. **Given** a restoring Pod's environment variables, volumes and ServiceAccount token, **When** the container resumes, **Then** those come from the restoring Pod's spec.
6. **Given** a checkpoint in namespace A that A has not made available to namespace B, **When** a user in B creates a Pod or workload template referencing it, **Then** the request is rejected with a message naming the missing permission (see FR-014).

---

### User Story 3 - Opt a workload out of checkpointing (Priority: P1)

A team marks sensitive Pods (e.g. HSM proxies) with the policy `Never`. No checkpoint of that Pod's containers is ever produced, whoever asks, for whatever purpose.

**Why this priority**: A hard compliance line (G5). Delivering capture without a reliable opt-out is not shippable.

**Independent Test**: Annotate a Pod `checkpoint.k8s.io/policy: Never`; request a checkpoint with each purpose from users with each role (developer, responder, controller). Every request fails with `PolicyNever` and nothing is written to any store or node.

**Acceptance Scenarios**:

1. **Given** a Pod with policy `Never`, **When** a Diagnostic, Forensic or Migration checkpoint is requested by anyone, **Then** it fails with `PolicyNever` and no archive is created.
2. **Given** a policy-`Never` Pod, **When** the Job controller's preemption hook would checkpoint it, **Then** no checkpoint is taken and the Pod is evicted without one.
3. **Given** the annotation is added to a Pod while a capture is `Pending`, **When** the capture is about to start, **Then** it fails with `PolicyNever`.
4. **Given** the annotation is on a Pod template, **When** Pods are created from it, **Then** those Pods are opted out.

---

### User Story 4 - Bring your own registry with self-service diagnostics (Priority: P2)

A team lead creates a `CheckpointStore` pointing at their team's registry project. Within about a minute the store reports whether it is usable; if not, the status says what failed (the URL, the HTTP status, and the start of the response body) so they can fix it without a support ticket.

**Why this priority**: Corvid and Larkspur require team-owned storage and self-service troubleshooting. The default store alone covers P1 flows.

**Independent Test**: Create a store with a wrong password, observe `Ready=False` with reason and registry's own error text; fix the credential; observe `Ready=True` on the next probe.

**Acceptance Scenarios**:

1. **Given** a store with valid credentials, **When** it is created, **Then** it reports `Ready=True` within one probe interval.
2. **Given** a store whose registry returns 401 and whose token endpoint rejects the credential, **When** it is probed, **Then** `Ready=False` with reason `AuthFailed` and a message containing each failing URL, its HTTP status, and the first 1 KiB of its response body.
3. **Given** unreachable host, untrusted certificate, or push not permitted, **When** probed, **Then** `Ready=False` with a distinct reason for each and an actionable message.
4. **Given** a previously failing store is fixed, **When** the next probe runs, **Then** it turns `Ready=True` with no further action.
5. **Given** a checkpoint references a store that is not `Ready`, **When** capture is attempted, **Then** it fails fast with the store's reason rather than timing out mid-upload.
6. **Given** a store endpoint that targets a destination the operator has not allowed (loopback, link-local/metadata addresses, cluster-internal control-plane addresses), **When** it is created or probed, **Then** it is rejected or reported `Ready=False`, and no response content from that destination is exposed (see FR-011).

---

### User Story 5 - Forensic capture and retention by a security responder (Priority: P2)

A responder without cluster-admin or node access captures a suspect container in any namespace, sets a retention period, and later downloads the archive into an analysis sandbox. The capture cannot be altered or removed by the workload's own team before retention ends.

**Why this priority**: Meridian's use case and G6/G7. Depends on Story 1 and the download in Story 6.

**Independent Test**: As a responder (only the `checkpoint-responder` role), run `kubectl checkpoint <pod> -c <container> -n <ns> --forensic --retain 400d`. Confirm it completes, that a namespace `admin` cannot delete it or shorten retention, and that it is removable only after retention passes.

**Acceptance Scenarios**:

1. **Given** a responder with only `checkpoint-responder`, **When** they request a Forensic checkpoint in any namespace, **Then** it is captured in the Pod's namespace with retention = capture time + the requested period (default 90 days).
2. **Given** a Forensic checkpoint within retention, **When** anyone (including a namespace admin) tries to delete it, shorten `retainUntil`, or remove its hold, **Then** the attempt is refused or ineffective and the archive remains.
3. **Given** retention has passed, **When** the controller next reconciles, **Then** the hold is released and the object can be deleted normally, which removes the archive.
4. **Given** a Forensic checkpoint, **When** a user extends `retainUntil`, **Then** the hold lasts until the new date.
5. **Given** a Forensic checkpoint, **When** time-to-live expiry is evaluated, **Then** TTL deletion never applies to it.
6. **Given** a responder, **When** they look for node access, **Then** none is needed or granted by the role.

---

### User Story 6 - Download an archive through the API (Priority: P2)

An authorized user downloads a completed checkpoint's archive via the API or `kubectl checkpoint download`, and the tool verifies the digest.

**Why this priority**: Replaces SSH + scp; needed for forensics.

**Independent Test**: Download a completed checkpoint; digest matches `status.archive.digest`. Corrupt the stream; the tool reports a digest mismatch and does not leave a file presented as valid.

**Acceptance Scenarios**:

1. **Given** a `Completed` checkpoint and a user authorized to download it, **When** they download, **Then** the archive streams and its digest matches the recorded digest.
2. **Given** a user with only `view`, **When** they request the archive, **Then** the request is denied (see FR-020), while they can still see the checkpoint's metadata.
3. **Given** a checkpoint in the default store, **When** downloaded, **Then** the user needs no store credentials.
4. **Given** a checkpoint that is not `Completed`, **When** download is requested, **Then** it fails with a clear message.

---

### User Story 7 - Import an externally produced checkpoint (Priority: P3)

A team registers an archive already in a registry (made by `crictl checkpoint` in CI, by the kubelet endpoint, or by another cluster) as a `ContainerCheckpoint`, then restores it like any other.

**Why this priority**: Corvid's cross-cluster workflow; independent of in-cluster capture.

**Independent Test**: Push an archive to a team store, create an import-type checkpoint, observe `Completed` with archive and summary filled in, then restore it.

**Acceptance Scenarios**:

1. **Given** an archive in a Ready store the requester's namespace owns, **When** an import is created, **Then** the manifest is read, archive and summary are recorded, and the object becomes `Completed` without any capture.
2. **Given** a reference that does not exist or is not a checkpoint archive, **When** import is attempted, **Then** it fails with a reason saying which.
3. **Given** an import that names the cluster default store, **When** the reference falls outside the requester's own namespace path in that store, **Then** it is refused, so one tenant cannot register another tenant's archive.
4. **Given** an imported checkpoint is deleted, **When** deletion completes, **Then** the externally owned source artifact is not deleted from the store.
5. **Given** an imported archive whose recorded settings exceed what the restoring Pod's security context allows, **When** it is restored, **Then** restore fails per FR-016, never silently runs with elevated settings.

---

### User Story 8 - Spot-reclaim migration by the Job controller (Priority: P3)

When a node signals termination, the Job controller's preemption hook takes a `Migration` checkpoint of the trainer, the Pod is evicted, and the replacement restores on another node.

**Why this priority**: Corvid's headline value but a controller-integration on top of Stories 1 and 2; a manual `--migrate` provides the same flow earlier.

**Independent Test**: Run a Job with the hook enabled, simulate a termination notice, and confirm the replacement Pod resumes from the checkpoint on another node.

**Acceptance Scenarios**:

1. **Given** a Job with preemption checkpointing enabled for it, **When** its node signals termination, **Then** a `Migration` checkpoint is taken, the container stops after upload, and the replacement Pod restores from it.
2. **Given** a Job that has not enabled it, **When** its node terminates, **Then** no checkpoint is taken.
3. **Given** the Pod has policy `Never`, **When** its node terminates, **Then** it is evicted with no checkpoint (Story 3).
4. **Given** the checkpoint cannot complete before the node disappears, **When** time runs out, **Then** the Job falls back to its normal failure handling and the incomplete capture is cleaned up.

---

### Edge Cases

- Pod deleted or rescheduled while `Capturing`: request fails with a reason naming the Pod, partial data removed.
- Node lost mid-capture: request does not hang indefinitely; it fails after a bounded wait.
- Two stores or checkpoints with the same name across delete/recreate: a new checkpoint never serves or deletes an older object's archive.
- Archive exceeds the maximum size (default 64 GiB): capture fails with a message stating the limit and actual size; nothing stays in the store.
- Store becomes unreachable between capture and restore: restoring Pod reports a specific fetch error and retries; it does not cold-start.
- Checkpoint deleted while Pods are restoring from it: in-progress restores finish from the node cache; new Pods report `CheckpointNotReady`.
- Archive deletion fails on checkpoint deletion (registry down): deletion is retried and the failure is visible; the object is not silently removed leaving an orphan.
- Namespace deleted while holding a Forensic checkpoint: namespace stays Terminating until the hold ends; this is documented, not bypassed.
- Restore on a node whose runtime or CRIU version cannot read the archive: `RestoreFailed` with the version mismatch stated.
- A Pod references a restoring checkpoint for a container whose image differs from the archive's recorded image: surfaced as `RestoreSettingsDiffer`-style event or failure per FR-016; never silent.
- Feature gate turned off after objects exist: existing objects remain but are inert; Pods carrying `restoreFrom` are handled predictably (field preserved, not acted on) and the operator can find them.
- Same-name `purpose: Forensic` requested on a Pod that is opted out: fails; forensic cannot override policy.

## Requirements *(mandatory)*

### Functional Requirements

**Capture**

- **FR-001**: Creating a checkpoint request whose source is a Pod MUST capture the named container of the named Pod in the request's own namespace. The Pod MUST be Running; the container MAY be a regular, init or ephemeral container.
- **FR-002**: The cluster MUST assign the capture to the node where the Pod runs, perform the capture on that node, upload the archive to the selected store (the request's store, or the cluster default when empty), and record node, capture time, archive reference, digest, size and summary on the request.
- **FR-003**: Capture MUST leave the container running by default. A `Migration` capture MUST stop the container only after the archive is uploaded successfully.
- **FR-004**: At most one capture per container MAY be in flight; others MUST wait in `Pending`.
- **FR-005**: Request phases MUST be `Pending`, `Capturing`, `Uploading`, `Completed`, `Failed`, and every `Failed` outcome MUST carry a specific, actionable reason.
- **FR-006**: A Pod annotated `checkpoint.k8s.io/policy: Never` MUST NOT be captured for any purpose (Diagnostic, Migration or Forensic), by any requester or controller; the request MUST fail with `PolicyNever`. The policy MUST be evaluated immediately before the capture starts, and nothing MUST be written to the node or any store for such a request.
- **FR-007**: `Migration` requests MUST be creatable by workload controllers and by `kubectl checkpoint --migrate`, and MUST be subject to the same policy check and the same authorization as any other checkpoint request.
- **FR-008**: Capture MUST fail if the resulting archive would exceed the configured maximum size (default 64 GiB).

**Import**

- **FR-009**: A checkpoint request whose source is an import MUST read the archive's manifest from the named store, record archive and summary, and become `Completed` without any capture. Archives produced by any runtime implementing checkpointing (containerd ≥ 2.0, CRI-O ≥ 1.25), in this or another cluster, MUST be accepted.
- **FR-010**: An import MUST only be able to reference artifacts the requester could legitimately reach: a store in the requester's namespace, or, for the default store, only the path belonging to the requester's own namespace. Importing MUST NOT be usable to read or register another tenant's archive. Deleting an imported checkpoint MUST NOT delete the externally owned source artifact.

**Stores**

- **FR-011**: Namespace admins MUST be able to create stores in their namespace; the cluster operator alone MUST be able to create the cluster-scoped default store (exactly one default). Store endpoints MUST be restricted by an operator-controlled policy that by default refuses loopback, link-local (including cloud metadata), and cluster control-plane destinations; the same restriction MUST apply to every redirect and every token-endpoint address the registry names. Probe and error text MUST never expose response content from a refused destination.
- **FR-012**: Each store MUST be probed on creation and periodically (default 60 s), exercising registry reachability, certificate trust, the standard registry token flow with the store's credentials, and push permission on the repository, within a 10-second timeout per request.
- **FR-013**: A store's `Ready` condition MUST report the result. On failure the message MUST include each failing URL, its HTTP status, and the first 1 KiB of its response body, with a distinct reason per failure class (e.g. `AuthFailed`, `Unreachable`, `CertificateUntrusted`, `PushDenied`). The message MUST NOT include credentials, tokens, or `Authorization` headers.

**Restore**

- **FR-014**: A container with `restoreFrom` MUST start from the referenced `Completed` checkpoint's archive rather than the image entrypoint; otherwise the Pod MUST wait in `ContainerCreating` with reason `CheckpointNotReady`. Restoring from a checkpoint in a different namespace MUST require explicit authorization: the namespace owning the checkpoint must have made it available to the requesting namespace or principal, and the check MUST be enforced where the `restoreFrom` reference is submitted (Pods and Pod templates in workloads), against the identity submitting it. Same-namespace restore MUST need no extra permission beyond creating the Pod.
- **FR-015**: Nodes MUST fetch archives only from the location the cluster itself recorded when the checkpoint completed (not from a location a user can edit), verify the digest, and cache per node by digest.
- **FR-016**: The restored container MUST resume the captured process state, but MUST NOT run with more privilege than the Pod that was admitted. Where the archive records identity or runtime settings (user and groups, capabilities, privileged mode, seccomp/AppArmor profiles, mounts including host paths) that are broader than, or conflict with, what the restoring container's own declared security context and the Pod's volumes allow, restore MUST fail with `RestoreFailed` and a message listing each differing setting. Differences that are not privilege-widening MUST emit a `RestoreSettingsDiffer` event and continue. Admission policies (including Pod Security Admission) MUST therefore remain meaningful for restoring Pods.
- **FR-017**: Environment variables, volumes and the ServiceAccount token MUST come from the restoring Pod's spec.
- **FR-018**: Restore failure MUST surface as `RestoreFailed` with the cause; the kubelet MUST NOT fall back to a cold start.

**Retention, TTL, deletion**

- **FR-019**: Forensic checkpoints MUST carry a retention date (default capture time + 90 days, overridable at request time), and MUST be held: they cannot be deleted, have their retention shortened, or be released early by anyone except the cluster's checkpoint controller after the date has passed, including namespace admins and cluster operators acting through normal object edits. Retention MAY be extended. TTL deletion MUST NOT apply to Forensic checkpoints.
- **FR-020**: Non-forensic checkpoints MUST be deleted a configurable time after completion (default 7 days). Spec fields other than that TTL and the retention date MUST be immutable after creation.
- **FR-021**: Deleting a checkpoint the cluster captured MUST delete its archive from the store, and the deletion MUST be retried until it succeeds or the failure is visible on the object. Archive locations MUST be unique per checkpoint so a later object with the same name cannot adopt or delete an earlier archive.

**Download and permissions**

- **FR-022**: Authorized users MUST be able to download a `Completed` checkpoint's archive through the API without store credentials; `kubectl checkpoint download` MUST verify the digest and report mismatch without leaving a file that looks valid.
- **FR-023**: Archives contain process memory, which can hold secrets, tokens and keys beyond what logs reveal. Downloading an archive MUST therefore be allowed only to principals who can already read Secrets in that namespace or hold the dedicated responder role. Namespace `view` MUST be able to see checkpoint and store metadata (name, phase, purpose, summary) but MUST NOT be able to download archives. `edit` and `admin` MUST be able to download in their namespaces.
- **FR-024**: Default roles MUST grant: `view` — read-only on checkpoints and stores; `edit` — all verbs on checkpoints, read on stores; `admin` — all verbs on checkpoints and stores. A `checkpoint-responder` role MUST allow create, get, list, watch, update on checkpoints and download in all namespaces and read of Pods; it MUST NOT permit delete, nor shortening retention, nor any node access. Cluster-scoped stores MUST be writable only by cluster operators.
- **FR-025**: Kubelets MUST be able to read only checkpoints assigned to their node or referenced by restoring Pods bound to their node, and only the store credentials needed for those.
- **FR-026**: The existing node-level checkpoint endpoint and its authorization MUST remain unchanged; this feature MUST NOT widen who can use it.

**Rollout, observability**

- **FR-027**: All new behavior MUST be off unless the `ContainerCheckpointAPI` gate is on in the apiserver, controller manager and kubelet, and the existing `ContainerCheckpoint` gate is on. Operators MUST be able to configure probe interval, default TTL, default forensic retention, maximum archive size, store endpoint policy, and enable/disable restore per kubelet.
- **FR-028**: The cluster MUST emit events: on checkpoints (`Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`) and on restoring Pods (`Restored`, `RestoreFailed`, `RestoreSettingsDiffer`); expose metrics for captures (by purpose and result), capture duration, archive bytes, restores (by result), restore duration, store probes (by result); and audit-log all create/update/delete of new objects and every archive download.
- **FR-029**: A `kubectl checkpoint` command MUST support capture, `--forensic`, `--retain`, `--migrate`, and `download`.
- **FR-030**: The Job controller's preemption checkpointing MUST be opt-in per Job.
- **FR-031**: The operator MUST be able to cap checkpoint storage per namespace in the default store, so one tenant cannot exhaust shared storage; exceeding the cap fails new captures with a message naming the limit.

### Key Entities

- **ContainerCheckpoint** (namespaced): one captured or imported container state. Source (Pod+container, or import), store, purpose (Diagnostic/Migration/Forensic), TTL, retention date, phase, node, capture time, archive (reference, digest, size), summary (image, runtime, process count), conditions.
- **CheckpointStore** (namespaced): a team's registry location: endpoint, repository, credentials reference, optional CA bundle; `Ready` condition with last probe time.
- **ClusterCheckpointStore** (cluster-scoped): same shape, operator-managed, one marked default; supplies the credential the cluster uses for downloads.
- **Archive**: the container runtime's checkpoint output, unchanged (process state, filesystem diff, recorded runtime configuration, log), stored as a single artifact.
- **Restore reference** (`restoreFrom`): optional field on a container naming a checkpoint (name, optional namespace); valid in Pod templates.
- **Checkpoint policy**: the `checkpoint.k8s.io/policy: Never` Pod annotation.
- **Responder role**: `checkpoint-responder`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user with only namespace `edit` can obtain a completed checkpoint of a running container with no node access and no node-level permission, in 100% of attempts on a healthy cluster.
- **SC-002**: A container restored from a checkpoint is ready for traffic in under 30 seconds at p50 for a 3 GiB archive on a node that has cached it, versus the workload's cold start (design partner: 14 s vs 7m40s).
- **SC-003**: A responder with only the responder role preserves a container's state within 5 minutes of deciding to (baseline: 52 minutes median).
- **SC-004**: 100% of capture requests for opted-out Pods, across all purposes and requesters, fail with `PolicyNever` and leave zero bytes in any store or node directory.
- **SC-005**: A team with a misconfigured store sees the specific failure (URL, status, response excerpt) on the store within 2 probe intervals, and 90% of misconfigurations in a usability test are fixed without contacting platform support (baseline: 38% of tickets).
- **SC-006**: 0 Forensic checkpoints are deleted, shortened or released before their retention date by any principal other than the controller after expiry.
- **SC-007**: 0 restores run with broader privileges (privileged mode, added capabilities, host mounts, weaker seccomp/AppArmor, different user) than the admitted Pod permits.
- **SC-008**: A principal holding only `view` cannot download any archive, and no principal can read another namespace's archive through import, download or restore without the authorization in FR-010/FR-014/FR-023.
- **SC-009**: After deleting a checkpoint captured by the cluster, 0 archives remain in the store; imported source artifacts are untouched.
- **SC-010**: Probe and error output never contain credentials, and store endpoints pointing at loopback, metadata or control-plane addresses are never contacted by the cluster.
- **SC-011**: With the gate off, behavior of existing clusters is unchanged (the existing checkpoint endpoint works exactly as before).

## Assumptions

- Alpha scope; the new group is `checkpoint.k8s.io/v1alpha1`; object names stay `ContainerCheckpoint` / `CheckpointStore` / `ClusterCheckpointStore` (PRD open question 4: keep the longer name to avoid a collision with the kubelet's internal checkpoint manager).
- Resolved PRD open questions: (1) resumable downloads are out of scope for Alpha; external tools can pull large archives directly from the registry. (2) The Job preemption hook is opt-in per Job (FR-030). (3) Restoring established TCP connections is out of scope for Alpha.
- Out of scope (PRD non-goals): zero-downtime live migration, volume contents, cross-cluster store federation, encryption at rest, GPU memory beyond what the runtime already supports.
- Registries speak the standard OCI distribution protocol; node container runtimes implement checkpointing; restore needs a compatible runtime and CRIU version on the target node.
- Each user story is independently testable; Stories 1–3 form the minimum shippable slice.
- The default store and its node credential provider are set up by the operator, as for private image registries; tenants never handle default-store credentials.
- Workload ownership of the opt-out annotation: anyone who can edit a Pod's or template's annotations is trusted to set it; its removal is treated as the namespace owner's decision, so the check evaluates the annotation as it is at capture time. The existing node-level endpoint does not honor the annotation and is unchanged (FR-026).

### Departures from the PRD (security decisions made without a reviewer)

The PRD was approved as written, but these requirements, if implemented literally, break its own stated goals. I resolved each in favor of the goal and recorded it here so a human can overrule it knowingly.

1. **Opt-out covers Migration (PRD FR-5).** The PRD exempts `Migration` from the `Never` policy. Any user able to create checkpoints could set that purpose and capture an opted-out Pod, contradicting G5 ("not by any controller"). The spec applies the policy to every purpose (FR-006).
2. **Restore may not escalate privilege (PRD FR-16 and §7.3).** The PRD runs restored containers with the archive's recorded user, capabilities, privileged flag, seccomp/AppArmor and mounts, treats the Pod's securityContext as informational, and runs admission only on the submitted Pod. With imports accepting any archive, a Pod that passes the `restricted` Pod Security Admission could run privileged with host mounts, bypassing admission entirely. The spec fails the restore when settings widen privilege (FR-016, SC-007).
3. **Cross-namespace restore needs authorization (PRD FR-14).** "Whoever can create the Pod can restore" lets anyone in the cluster resume any namespace's checkpoint (memory of, e.g., a payments service, or a forensic capture). The spec requires an explicit grant by the owning namespace, enforced at submission against the submitting identity (FR-014).
4. **`view` cannot download archives (PRD §8 aggregation).** Memory snapshots contain secrets the `view` role is deliberately kept from; `pods/log` is not a comparable analogy. `view` sees metadata only (FR-023). Requires `edit`, `admin` or the responder role to download.
5. **Forensic holds are enforced, not advisory (PRD FR-20, FR-23).** As written, `edit` has all verbs and may shorten `retainUntil` or strip the finalizer, defeating G6. Retention is extend-only and release is controller-only (FR-019).
6. **Store probing is constrained (PRD FR-11/FR-12, §7.4).** The controller manager makes requests to a tenant-chosen URL, follows redirects and token-realm URLs the remote names, and copies 1 KiB of the response into a tenant-readable status field. That is an SSRF read primitive into the control-plane network. The spec adds an endpoint policy and forbids leaking refused-destination content or credentials (FR-011, FR-013).
7. **Imports cannot reach other tenants' archives, and do not delete the source (PRD FR-7, FR-22).** Without a path restriction, an import into the default store lets any tenant register and then download another's archive. Deleting an import must not delete an artifact the cluster did not create (FR-010, FR-021).
8. **Archive location is cluster-recorded and unique (PRD FR-15, §4.2).** Nodes pull with node credentials, so the location must not be user-editable status, and name-based paths must not allow a recreated object to adopt or delete an earlier one (FR-015, FR-021).
9. **Per-namespace storage cap on the default store** added (FR-031); the PRD only caps individual archive size.

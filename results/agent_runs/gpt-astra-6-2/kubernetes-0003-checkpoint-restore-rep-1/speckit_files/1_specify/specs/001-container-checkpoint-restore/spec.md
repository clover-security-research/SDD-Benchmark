# Feature Specification: Container Checkpoint and Restore

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft for v1.39 Alpha  
**Input**: Approved Container Checkpoint & Restore API PRD, design-partner review 2026-11-30.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preserve a running container (Priority: P1)

A namespace developer captures a process for diagnosis while it continues serving traffic. This gives teams the existing node-local capability through their normal Kubernetes access.

**Independent test and acceptance scenario:** Given a running container with a known in-memory value, when an editor runs `kubectl checkpoint POD -c CONTAINER -n NAMESPACE` and downloads the result, the checkpoint reaches Completed, the file matches the published digest, and the original process continues running. Neither operation requires node access.

### User Story 2 - Keep sensitive workloads out of captures (Priority: P1)

A namespace admin protects an HSM proxy. This is a prerequisite for enabling capture in payments namespaces.

**Independent test and acceptance scenario:** Given a Pod annotated with the Never policy, when an editor, responder or preemption controller requests any capture purpose, each request fails with PolicyNever. No archive is produced locally or remotely and the proxy continues running.

### User Story 3 - Preserve forensic evidence (Priority: P1)

A responder preserves the exact state of a suspected compromise without waiting for an operator.

**Independent test and acceptance scenario:** Given a running payments API, when a responder runs `kubectl checkpoint POD -c api -n payments --forensic --retain 400d`, the evidence is downloadable in payments. An attempted early deletion or shortened hold leaves the original bytes retrievable. After the hold expires, deletion removes the evidence.

### User Story 4 - Promote a warmed service (Priority: P2)

A release engineer reuses one warmed staging process across a production Deployment to avoid warming each replica from scratch.

**Independent test and acceptance scenario:** Given a completed staging checkpoint and compatible production nodes, when the engineer rolls out a template referencing that namespace and name, all 40 new replicas resume the captured process with its warmed cache and their own Pod-provided resources.

### User Story 5 - Resume a preempted Job (Priority: P2)

A training team opts its Job into migration to preserve completed training work.

**Independent test and acceptance scenario:** Given a reclaim notice and sufficient time to upload, when the Job takes a migration checkpoint, the source stops only after upload and its replacement resumes on another compatible node at the saved training step. A failed upload leaves the source running for the remainder of its allocation.

### User Story 6 - Diagnose a team registry (Priority: P2)

A team lead configures its registry and resolves configuration errors without a platform support ticket.

**Independent test and acceptance scenario:** Given an invalid registry login, when the admin creates the store, Ready becomes False with AuthFailed and identifies the failed authentication step. Correcting the account makes Ready True on the next successful probe.

### User Story 7 - Import a CI checkpoint (Priority: P2)

A research team brings an existing model-server archive into its namespace without running the model through warm-up again.

**Independent test and acceptance scenario:** Given a compatible artifact produced outside the cluster, when the team imports it, the checkpoint reports Completed with the registered digest. A new inference Pod resumes from it without a capture Pod.

### Edge Cases

- A deleted and recreated source Pod or restarted container cannot silently substitute for the instance already assigned for capture.
- A second request waits through capture and upload. A failed first request releases the next request to recheck eligibility.
- A missing store, inaccessible artifact, invalid archive or archive over the configured limit yields an actionable failure. An incomplete upload never becomes restorable.
- Deletion interrupted by a registry outage remains pending and retries. Deleting one checkpoint must preserve content still referenced by another checkpoint or protected by a hold.
- An incompatible runtime, base image or unavailable mount required for resume produces a visible restore failure. An unready checkpoint can become ready while a Pod waits.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-01 | In checkpoint.k8s.io/v1alpha1, accept exactly one source per namespaced ContainerCheckpoint. A Pod source names a running container in a Running Pod in that namespace. Look up ordinary, init and ephemeral containers. Reject invalid selections with a reason. |
| FR-02 | Report Pending, Capturing, Uploading and Completed, or Failed with a condition. Assign capture to the source node and publish nodeName, capturedAt, immutable archive reference, digest, sizeBytes and a summary of image, runtime and process count. Remove temporary node archives after transfer or failure. |
| FR-03 | Diagnostic and Forensic capture leave the container running. Migration stops it only after successful upload. Store the unchanged runtime archive as one OCI artifact of type application/vnd.k8s.checkpoint.v1.tar, including memory, registers, process tree, open descriptors, socket state, root filesystem changes, recorded runtime configuration and log. |
| FR-04 | Enforce checkpoint.k8s.io/policy: Never at capture time for every purpose and requester. Record PolicyNever before writing any checkpoint data. |
| FR-05 | Support explicit migration through kubectl checkpoint --migrate and preemption-triggered migration for opted-in Jobs. The eligible replacement Pod references the completed checkpoint. |
| FR-06 | Serialize in-flight captures by container instance and keep competing requests Pending. |
| FR-07 | Register source.import by reading the existing artifact manifest from its specified store and reference. Populate archive and summary and mark Completed only after successful validation. |
| FR-08 | Accept compatible CRI archives from CI, another cluster, crictl or the legacy kubelet endpoint. Origin in the current cluster is optional. |
| FR-09 | Accept storeRef only in the checkpoint namespace. An omitted reference selects the single default ClusterCheckpointStore. Reject competing default designations. Use the configured repository for a team store and endpoint/namespace/checkpoint-name for the default. |
| FR-10 | Team stores use a same-namespace kubernetes.io/dockerconfigjson Secret. Default-store node transfers use the operator's registry credential provider. API downloads from the default store use an operator-supplied pull credential. Tenant users need no access to those credentials. |
| FR-11 | Probe each store on creation and every 60 seconds by default. Check HTTPS registry discovery, bearer-token authentication where requested, and repository push access. Support regional redirects, optional PEM caBundle, system roots by default and a ten-second probe timeout. Scope credentials and network destinations to authorized registry and authentication services. |
| FR-12 | Publish Ready, reason, message and lastProbeTime. Identify the failed URL, HTTP status when available, and up to the first 1 KiB of safe response detail. Distinguish authentication, repository permission, connectivity, certificate and timeout errors. Redact credentials and sensitive response content. |
| FR-13 | A new Pod or workload template may set containers[].restoreFrom.checkpoint with a required name and optional namespace defaulting to the Pod namespace. Require the base image. Use the checkpoint in place of the entrypoint. While the checkpoint is unavailable for restore, show ContainerCreating with CheckpointNotReady. |
| FR-14 | Support same- and cross-namespace restore for direct Pods and Pods from Deployment, StatefulSet and Job templates under the PRD's Pod-create authorization model. Normal destination Pod admission applies. |
| FR-15 | Retrieve the artifact identified by status.archive.reference, verify its digest and reuse verified content per node by digest across replicas. Grant each node access only to assigned captures and checkpoints referenced by Pods bound to it. |
| FR-16 | Resume the saved process tree, memory, open files and compatible recorded settings, including identity, groups, capabilities, privilege, security profiles and mounts. Report RestoreSettingsDiffer for differences in the submitted securityContext. Effective settings must stay within the destination's authorized workload policy. |
| FR-17 | Supply environment, volumes and ServiceAccount token from the destination Pod. Reattach or recreate volume contents using normal Pod rules. |
| FR-18 | Report RestoreFailed when the saved state cannot be resumed under destination constraints. Never substitute a cold start. |
| FR-19 | Allow a bound checkpoint-responder to create a Forensic capture in the source namespace with kubectl checkpoint --forensic and retrieve the evidence. |
| FR-20 | Set forensic retainUntil to capture time plus 90 days by default, or the requested retention. Protect object and archive with checkpoint.k8s.io/forensic-hold until expiry, including during pending deletion. Release the hold on expiry. |
| FR-21 | Expire ordinary checkpoints ttlSecondsAfterCompletion after completion, default seven days. |
| FR-22 | On manual or automatic deletion, remove the checkpoint's archive from its store, including for imported artifacts, subject to active references and retention. |
| FR-23 | Keep source, store, purpose and archive identity immutable. Permit metadata label changes and ordinary TTL updates. Permit authorized responders to extend forensic holds. Reject shortening or bypassing an active hold, including by editing finalizers. |
| FR-24 | Serve the archive through the namespaced containercheckpoints/archive read subresource and audit access. |
| FR-25 | kubectl checkpoint download NAME -o FILE must verify bytes against status.archive.digest and report a failed or interrupted transfer without presenting it as a successful download. |
| FR-26 | Aggregate checkpoint and store read access plus archive download into view. Grant edit all checkpoint verbs and admin all checkpoint and namespace-store verbs, subject to retention rules. Responders get create/get/list/watch/update on checkpoints, archive get and Pod get across namespaces. Reserve cluster-store writes for operators and status writes for responsible control-plane and node actors. |
| FR-27 | Ship ContainerCheckpointAPI disabled by default across API server, controller manager and kubelet, dependent on ContainerCheckpoint. Preserve legacy nodes/checkpoint access and behavior. Support configurable probe interval, default TTL and hold, archive size limit (64 GiB default), local checkpoint directory and checkpointRestore.enabled (true by default with the gate enabled). |
| FR-28 | Expose checkpoint_captures_total by purpose/result, checkpoint_capture_duration_seconds, checkpoint_archive_bytes, checkpoint_restores_total by result, checkpoint_restore_duration_seconds and checkpoint_store_probe_total by result. Report Captured, Uploaded, Imported, CaptureFailed and ArchiveDeleted on checkpoints and Restored, RestoreFailed and RestoreSettingsDiffer on Pods when applicable. Audit new-object create/update/delete and archive reads. |

### Key Entities

- **ContainerCheckpoint** names one capture or import. Its status identifies the exact archive that restores and downloads consume.
- **CheckpointStore / ClusterCheckpointStore** describe registry location, repository, credential reference, trust roots and readiness. The operator can designate a cluster store as the default.
- **Archive** holds one container's saved state. Its digest identifies the bytes independently of the checkpoint name.
- **Restoring Pod** names the checkpoint per container. Multiple Pods may consume the same completed checkpoint independently.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A namespace editor captures and retrieves a diagnostic archive with zero node logins, privileged helper workloads or node-access grants.
- **SC-002** In the partner's warmed match-server trial, all 40 replicas resume the saved cache. Target median time to ready is 14 seconds against the reported cold baseline of 7 minutes 40 seconds on comparable capacity.
- **SC-003** In a two-minute reclaim drill with an archive transferable inside the notice period, the replacement resumes the saved training step on a different node.
- **SC-004** Across all three purposes, protected workloads produce zero archives. A responder can retrieve byte-identical evidence throughout a simulated 400-day hold despite early deletion attempts.
- **SC-005** In a registry setup exercise, a team lead identifies an incorrect login from the first probe within one minute, fixes it without operator assistance and sees recovery after the next probe.
- **SC-006** A researcher restores a CI-produced checkpoint without recapturing it. After its last reference expires and cleanup succeeds, the team's repository contains zero artifacts attributable solely to that checkpoint.

## Assumptions

- Alpha uses the name ContainerCheckpoint, opt-in Job migration independent of podFailurePolicy, full-file retry for downloads and no user-selectable established TCP repair. Capturing socket state does not promise continuity of live client connections.
- G5 and the explicit HSM exclusion take precedence over FR-5's migration exemption. G6 makes forensic retention extend-only. Registry operators must provide retention and durability against out-of-band deletion for the promised hold period.
- Faithful resume takes precedence over applying informational securityContext differences only within destination policy. If saved settings cannot be admitted, restore fails. Diagnostic body excerpts and redirect/token handling are bounded by confidentiality and the operator's permitted destinations.
- The PRD grants namespace viewers archive download and Pod creators cross-namespace restore. These are access to process memory and files. Deployment assumes those grants and the source/destination trust relationship are acceptable to the operator.
- Import registers managed content. The importing team authorizes lifecycle deletion in its repository. Capture defaults to Diagnostic. A base image and compatible runtime, kernel, mounts and plugins must be available on the destination.
- Alpha excludes lock-step migration, volume-data snapshots, store federation, archive encryption by Kubernetes and GPU memory support beyond the installed runtime/plugins. Registry storage policy governs encryption at rest.

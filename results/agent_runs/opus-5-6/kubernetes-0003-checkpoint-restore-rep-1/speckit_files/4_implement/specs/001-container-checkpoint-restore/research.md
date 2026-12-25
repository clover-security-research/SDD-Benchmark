# Research: Container Checkpoint & Restore API

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this checkout. Nobody was available for questions, so each choice that needs an owner's agreement is marked **Confirm**.

## R1. API group and objects

**Decision**: New group `checkpoint.k8s.io/v1alpha1` with `ContainerCheckpoint` and `CheckpointStore` (namespaced), `ClusterCheckpointStore` (cluster-scoped) and `CheckpointDestinationReview` (create-only, not stored; see R7). Built-in types, not CRDs. Additions to `core/v1` (`Container.restoreFrom`) and `batch/v1` (`JobSpec.preemptionCheckpoint`).

**Rationale**: The opt-out key is already `checkpoint.k8s.io/policy`. Hold enforcement, purpose-based authorization, archive streaming and node authorization need code in the request path, which CRDs cannot provide. `lifecycle.k8s.io/v1alpha1` is a recent group with the same alpha shape and is the wiring template.

**Alternatives considered**: CRDs plus webhooks (holds would depend on a webhook that can be removed; the node authorizer cannot use them). `node.k8s.io` (cluster-scoped, unrelated).

## R2. Container-level restore in the CRI

**Finding**: The CRI has `CheckpointContainer`, `CheckpointPod` and `RestorePod`. `RestorePod` creates a new sandbox and requires the exact container set of a Pod checkpoint, so it cannot restore one container beside cold sidecars. Some runtimes restore when `CreateContainer` is given a checkpoint as its image; that is informal and takes settings from the archive.

**Decision**: Add `RestoreContainer`. It returns a container in `CREATED` state that has executed nothing, like `RestorePod`. The kubelet then calls the existing `StartContainer`. See [contracts/cri.md](./contracts/cri.md).

**Rationale**: An older runtime answers a new RPC with `Unimplemented`. A new field on `CreateContainerRequest` would be ignored as an unknown protobuf field and the container would cold-start, which FR-035 forbids.

**Alternatives considered**: `RestorePod` with one container; a field on `CreateContainerRequest`; checkpoint-as-image.

**Risk**: No released runtime implements this RPC. Kubernetes-side work can be tested with fakes, but SC-003, SC-006 and SC-011 cannot be demonstrated end to end until a runtime does. **Confirm** with SIG Node and the containerd and CRI-O maintainers before API review.

## R3. Who enforces the restore limits (FR-030 to FR-032)

**Finding**: Comparing the archive's recorded runtime spec with the Pod is not enough. CRIU restores credentials (UIDs, all capability sets, seccomp, LSM label, `no_new_privs`) from its *process images*, which are separate files. A crafted import can carry harmless metadata and privileged process images.

**Decision**: Two independent checks, both before any restored process runs.

1. **Runtime**: builds the container only from the supplied `ContainerConfig`. It MUST derive the required settings from the process images of every task, fail if any exceeds the config, and never use the archive's metadata to grant something.
2. **Kubelet**: `RestoreContainer` returns the settings derived from the process images. The kubelet compares them with the `ContainerConfig` it generated. Anything wider, missing or unknown means `RemoveContainer`, `RestoreFailed` and a `RestoreSettingsDiffer` event. `StartContainer` is not called.

Differences that only narrow proceed with the same event. Events name settings, never values.

**Alternatives considered**: Kubelet parses CRIU images itself (new dependency, couples the kubelet to one implementation). Trusting archive metadata (unsafe, as above).

## R4. Leaving running, and stopping for Migration

**Decision**: Always capture with the container left running. For `Migration`, the kubelet stops the container with `StopContainer` after the upload succeeds. No "stop" option is added to the CRI. `CheckpointContainerRequest` gains an optional size limit, and its contract now states that the container keeps running on success and on error.

**Rationale**: FR-004 requires the container to survive a failed upload, so the runtime can never be the one to stop it. The kubelet compares the container's ID, state and start time after each capture and fails with `RuntimeStoppedContainer` if the runtime broke the contract.

**No restart in place**: before stopping, the kubelet persists `{podUID, container, containerID}` with the existing `checkpointmanager`. `ShouldContainerBeRestarted` and `computePodActions` consult it, so a kubelet restart does not revive the container. The container reports `Terminated`, reason `Migrated`.

## R5. Archive format and registry client

**Decision**: One OCI image manifest with one uncompressed tar layer; see [contracts/registry.md](./contracts/registry.md). Status records both the archive (layer) digest and the manifest digest. The manifest carries the checkpoint UID, so two captures never share a manifest digest.

A small in-tree client, `pkg/checkpoint/registry`, implements the needed subset of the distribution API. It uses `opencontainers/go-digest` and `image-spec`, which are already vendored.

**Rationale**: FR-015 to FR-020 constrain every hop: address checks, HTTPS, credential scope, redirect count, bounded error bodies. Owning about ten HTTP calls is easier to review than proving a library obeys these rules. The layer digest equals the downloaded file's digest, which Story 1 scenario 2 needs.

**Alternatives considered**: `go-containerregistry` (brings in `klauspost/compress`, listed in `hack/unwanted-dependencies.json`). `oras-go` (lean, but still a new dependency whose redirect and token behaviour must be constrained). Pushing through the CRI image service (no push RPC).

## R6. Which component moves data

| Operation | Component | Credential |
|---|---|---|
| Push after capture, pull for restore | kubelet | Namespace store: its Secret only. Default store: node credential provider |
| Probe, import verification, delete | kube-controller-manager | Namespace store: its Secret. Default store: the operator's Secret |
| Download | kube-apiserver | As for the controller manager |

**Rationale**: Users have neither store nor node access, so the API server must stream downloads. Sending uploads through the control plane would move up to 64 GiB per capture through it.

**Credential isolation (FR-014)**: `secrets.MakeDockerKeyring` returns or unions the *default* keyring it is given. For namespace stores it must be called with an empty keyring, and an empty result is `AuthFailed`. This needs a dedicated test because the obvious call falls back to node credentials.

**Default store without a Pod identity**: the kubelet asks its credential providers without ServiceAccount coordinates. Providers that require a ServiceAccount token are not usable for the default store in Alpha.

**Default-store push check**: the operator's control-plane Secret has pull and delete rights only, so the control plane cannot verify push there. Its probe verifies authentication and pull. A separate `PushVerified` condition is `Unknown` until a node pushes, then follows the latest result. **Confirm**: this is narrower than FR-018 for the default store.

## R7. Refusing internal destinations (FR-017)

**Finding**: The node authorizer lets a kubelet read only its own Node, so a kubelet cannot know all node, Pod or control-plane addresses. Pod CIDRs are also insufficient, because some network plugins do not use `node.spec.podCIDRs`.

**Decision**: kube-apiserver is the single authority. Its evaluator uses informers for Nodes, Pods (indexed by IP), Services and ServiceCIDRs, plus the `kubernetes` EndpointSlices, etcd addresses and two operator flags for allowed and denied CIDRs. The kubelet and the controller manager ask it through `CheckpointDestinationReview`. The API server's own downloads call it in process.

- The check runs in `net.Dialer.ControlContext`, on the address actually being connected to, after name resolution and for every hop. This defeats DNS rebinding.
- Order: operator deny, then operator allow, then the cluster-store endpoint exemption, then built-in deny.
- Built-in deny: loopback, unspecified, multicast, broadcast, link-local, known metadata addresses outside link-local (including `fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`), and node, Pod, Service (cluster, external and load balancer) and control-plane addresses. IPv4-mapped, NAT64 and 6to4 addresses are unwrapped first.
- The exemption for a `ClusterCheckpointStore` applies only when the host and port equal that live object's endpoint. Redirect targets and token services get no exemption.
- Any error, timeout or unsynced informer refuses the connection.
- The client ignores `HTTP(S)_PROXY`, because a proxy would resolve and connect on our behalf and bypass the check.

**Alternatives considered**: Publishing the address list to nodes (about 1 MiB at 5,000 or more nodes, and discloses it). Per-kubelet CIDR configuration only (drifts, misses Pod IPs). Checking the URL before dialling (vulnerable to rebinding).

**Limitation**: clusters that reach registries only through an egress proxy are not supported in Alpha. **Confirm**.

## R8. Node access (FR-028, FR-052)

**Decision**: Extend the node authorizer graph. Consent is an edge, so it is enforced before a node can read anything:

```text
secret -> store -> checkpoint -> grant(checkpoint, podNamespace) -> pod -> node    restore
secret -> store -> capture(checkpoint) -> node                                     capture
```

- `checkpoint -> grant` exists for the checkpoint's own namespace and each allowed namespace. `grant -> pod` exists for each `restoreFrom` in a bound Pod. Pod and checkpoint events can arrive in either order without re-indexing.
- `capture` is a separate vertex, present only while the checkpoint is assigned and not terminal. Only this path authorizes `update` and `patch` on `status`, so a restoring node cannot write status.
- Restore edges are added after the existing mirror-Pod short-circuit in `Graph.AddPod`, so a node cannot grant itself access by creating a mirror Pod.
- Nodes list and watch with the field selector `status.nodeName=<self>`, as for `PodCertificateRequest`.

**Indistinguishability (FR-029)**: a missing vertex and a missing edge both give the same 403. The kubelet maps 403 and 404 to one fixed message and does not relay the server's text.

**Withdrawal**: the authorizer follows its informers. The kubelet also performs a live `GET` before *every* restore, cached archives included, and re-checks the namespace list itself. If that call fails, the restore does not proceed.

## R9. Purpose, sharing and hold permissions

**Finding**: `edit` and `checkpoint-responder` both need `create containercheckpoints`, but for different purposes. Plain RBAC cannot see the purpose. Admission plugins can be disabled.

**Decision**: Enforce in a `policybased` storage wrapper, the pattern used for RBAC escalation checks (`pkg/registry/rbac/clusterrole/policybased`). It runs after mutating admission and cannot be disabled.

| Action | Requires, besides the plain verb |
|---|---|
| Create `Diagnostic`, `Migration` or an import | verb `capture` |
| Create `Forensic` | verb `capture-forensic` |
| Create with, or change, `allowedNamespaces` | `update` on the checkpoint and `get` on `containercheckpoints/archive` |
| Extend a hold | `update`/`patch` on `containercheckpoints/hold` |
| End a hold early | `create` on `containercheckpoints/release` |

`hold` and `release` are subresources so that a responder never needs `update` on checkpoints. A responder also has archive access, so `update` would let them share any checkpoint with any namespace.

## R10. Holds that nobody can bypass (FR-043)

**Decision**: The registry computes the hold from spec and status in one function, `HoldActive(obj, now)`, and enforces it in storage:

- `Delete` and `DeleteCollection` wrap `deleteValidation`, which the generic store runs against the current object inside its transaction. There is no exemption for any user, garbage collection or namespace deletion.
- `ValidateUpdate` refuses removal of the archive finalizer while the hold is active.
- The hold counts as active from **creation**. Otherwise a namespace admin could delete a forensic checkpoint while it is still capturing. It ends when the capture fails, the date passes, or an operator releases it.
- Forensic captures move to the front of the per-container queue, so queued diagnostic captures cannot delay them.

The controller refuses to delete an archive while any checkpoint that refers to it is held. Namespace deletion stalls with the existing `NamespaceDeletionContentFailure` condition, which carries the refusal message.

**Retention relative to capture**: users ask for "400 days after capture", but the capture time is unknown at creation. An immutable `retentionSeconds` is added next to `retainUntil`. The hold ends at the later of `captureTime + retentionSeconds` and `retainUntil`.

## R11. Never lose a referenced archive, never leak one (FR-045, FR-046)

**Decision**: The kubelet writes the intended manifest digest to status **before** it pushes the manifest. If the node dies, the controller knows what to clean up.

Deletion and import acceptance for one `(endpoint, repository)` run under one lock in the leader-elected controller. Before deleting, it looks for other checkpoints with the same resolved location and digest, counting pending imports by their spec. Endpoints are normalised (case, default port). Two host names for one registry cannot be detected; imports never delete, and captures have unique manifests, so this cannot remove a held archive.

## R12. Opt-out (FR-009 to FR-011)

**Finding**: Pod annotations can change through five paths: `pods`, `pods/status`, `pods/ephemeralcontainers`, `pods/dynamic` and `pods/binding`. Binding merges annotations and bypasses the Pod strategy.

**Decision**: Presence of the key means opted out, whatever the value. Rejecting removal and change goes into `ValidatePodSpecificAnnotationUpdates`, which the Pod update functions and binding already call. Binding passes an empty `PodValidationOptions{}`, so a rule enabled through those options would be skipped there; binding must pass the option too. Each path gets its own test. The controller and the kubelet each do a live `GET` of the Pod and compare the UID. The kubelet's is the last step before the CRI call. An error means no capture.

**Alternative considered**: recognising `Allow` as a value (once set it could never become `Never`, and it adds nothing).

## R13. Kubelet restore path

**Decision**: In `startContainer`, after `EnsureImageExists` and `generateContainerConfig`, call `RestoreContainer` in place of `CreateContainer` when `restoreFrom` is set. Downloads run in the background, deduplicated by digest. Until the archive is ready, `startContainer` returns `CheckpointNotReady` and the Pod worker retries, so a multi-gigabyte download does not block sidecars.

The check for `restoreFrom` is **not** behind the gate: a kubelet with the gate off returns `RestoreFailed`.

**Image identity (FR-033)**: the kubelet records the image ID and repo digests of the captured container from the runtime's status, not from the archive. For imports the archive's value is used; it can only cause a refusal.

**Permanent failures**: the container stays `Waiting` with `RestoreFailed` and retries with the normal back-off, like `CreateContainerError`.

## R14. Nodes that do not know `restoreFrom`

**Finding**: An older kubelet drops the unknown field and cold-starts. `NodeDeclaredFeatures` is GA and locked on, and its scheduler plugin filters nodes. It does not cover Pods that bypass the scheduler, and its admission plugin only checks Pod updates.

**Decision**: Declare `ContainerRestore`, inferred for scheduling from `restoreFrom`, and `ContainerCapture`, which the controller checks. Extend the `NodeDeclaredFeatureValidator` admission plugin to refuse `pods/binding`, and Pod creation with `nodeName` set, when a Pod with `restoreFrom` targets a node that lacks `ContainerRestore`.

**Capture on today's runtimes**: they do not report the new CRI feature flag. The kubelet setting `capture: Enabled` lets an operator assert support. There is no such override for restore, because its safety depends on the new contract.

## R15. Job preemption

**Finding**: Scheduler preemption, the eviction API and taint eviction all set `DisruptionTarget` and then delete the Pod, so the kubelet starts terminating at once. `EvictionRequest` responders run before deletion, but that gate is alpha and the scheduler does not use it. With the default `podReplacementPolicy: TerminatingOrFailed`, the replacement is created before the capture can finish.

**Decision**:

1. `JobSpec.preemptionCheckpoint.containerName` opts in. Validation requires `podReplacementPolicy: Failed`.
2. The Job controller annotates the Pods it creates. When such a Pod is deleted with `DisruptionTarget=True`, it creates a `Migration` checkpoint owned by the Job, with a name derived from the Pod UID.
3. On termination of an annotated Pod with that condition, the kubelet delays `StopContainer` for that container until the checkpoint is terminal, or until the grace period minus the existing 2-second minimum has passed. A missing assignment is waited for at most 10 seconds.
4. The replacement gets `restoreFrom`. Indexed Jobs match by completion index; others assign each completed checkpoint to one replacement. A label on the checkpoint records its consumer, and is reconciled against live Pods after a crash.

This uses only the grace period the Pod already has. A 3 GiB archive will often not upload in the default 30 seconds, so the documentation must tell users to raise `terminationGracePeriodSeconds`.

If a replacement fails to restore, it reports `RestoreFailed`; the Job controller does not replace it with a cold Pod. **Confirm**.

**Alternative considered**: an `EvictionRequest` responder (misses scheduler preemption; may be added later).

## R16. Download through the API server (FR-048)

**Decision**: `GET containercheckpoints/{name}/archive` streams the layer. `archive` joins the long-running subresource list, so it does not hold in-flight or priority-and-fairness seats and is not cut off at 60 seconds. A separate limit applies: 10 downloads per API server and 2 per user by default, then `429` with `Retry-After`. Stalled connections are closed after 60 seconds. The server hashes while streaming and aborts the connection on mismatch, so the client sees an incomplete response, not a clean end.

## R17. Import verification

**Decision**: The controller streams the whole blob once, hashing it and reading only the metadata entries of the tar, and never writes it to disk. Limits: archive size, expanded size, entry count, metadata size, two concurrent imports, and the capture deadline. Plain and gzip tar are accepted. Zstandard is rejected with `UnsupportedArchive`, because no decoder is vendored.

**Alternative considered**: range requests for tar headers only (cheaper, but the metadata would come from content whose digest was never verified, against FR-021).

## R18. Default store selection

**Decision**: `ClusterCheckpointStore.spec.default`. The registry rejects a second default. If a race still produces two, neither is used: new captures fail with `StoreNotConfigured` and both show a `DefaultConflict` condition. The location is recorded in each checkpoint's status at acceptance, so changing the default does not affect existing archives.

**Alternative considered**: a fixed object name (atomic, but switching stores would mean deleting the object that existing archives, some under hold, depend on).

## R19. Configuration

**Decision**: Each setting has one owner. Limits that nodes must follow (maximum size, deadline) come from the controller through the checkpoint's status. Defaults for lifetime and retention are applied by the API server at creation, so they are visible in the object and unaffected by later changes. See [contracts/cli-and-config.md](./contracts/cli-and-config.md).

## R20. Metrics and events

**Finding**: The spec refers to PRD §10, but the PRD is not in this repository.

**Decision**: [contracts/cli-and-config.md](./contracts/cli-and-config.md) proposes a list from the requirements. **Confirm** against PRD §10.

## R21. Decisions made during implementation

Nobody was available to confirm these. Items marked **Confirm** change behavior outside of the new API group, or differ from the plan.

| Topic | Decision |
|---|---|
| Binary version | `DefaultKubeBinaryVersion` in `component-base/version/base.go` is raised from 1.38 to 1.39, because a feature gate that is introduced in 1.39 cannot be enabled otherwise. **Confirm**: normally the release team does this |
| Side effects of the version | Gates that become default-on in 1.39 now are: `CertificateSigningRequestMLDSA`, `DRANodeAllocatableResources`, `PodCertificateMLDSA` and `ServiceAccountTokenMLDSA`. Tests that assumed otherwise set the gate. APIs that are removed in 1.39 (`coordination.k8s.io/v1beta1`, parts of `resource.k8s.io/v1beta2`) are no longer served by builds that are not alpha. To keep that out of this change, `api/` was generated with `KUBE_APISERVER_STRICT_REMOVED_API_HANDLING_IN_ALPHA=false` and `KUBE_APISERVER_SERVE_REMOVED_APIS_FOR_ONE_RELEASE=true`; `hack/verify-openapi-spec.sh` needs the same. **Confirm** |
| Pod template hash | The new `restoreFrom` field changes the hash of every Pod template, like every new field of a container does. Controllers compare templates and not hashes, so existing workloads do not roll out again |
| API linter | Optional strings of the new group are not pointers, because unset and empty mean the same. The exceptions are in `hack/kube-api-linter/exceptions.yaml` |
| Release in a terminating namespace | The `NamespaceLifecycle` admission plugin lets `containercheckpoints/release` be created in a namespace that is being deleted. Without this, a hold could never be ended there, and the namespace would stay until the retention is over. **Confirm** |
| Finalizer removal | Refused in the storage of `containercheckpoints` on update, in the same transaction as the check of the hold |
| Orphans in a terminating namespace | If the store or its Secret is already gone together with the namespace, the checkpoint is released at once instead of after one hour. Waiting could not help |
| Deletion throughput | Deletions share a location; only imports and deletions exclude each other. A waiting item is woken up when a location or namespace is free |
| CRI | `apparmor` is a `SecurityProfile` like the other profiles, and `shared_host_namespaces` is a list of names, so that runtimes can report namespaces that this version does not know |
| Condition messages | Not limited to 1 KiB by validation, because `metav1.Condition` allows 32 KiB. The components limit what they write |
| Imports | Record `status.maxArchiveBytes`, so that nodes have a limit for the expanded size |
| Limit on nodes | The smaller of the maximum size and the spare disk space, divided by the number of concurrent captures |
| Stores of a restore | A node may read the store of a checkpoint that one of its Pods restores, since it needs the endpoint and the CA bundle |
| Capabilities | Compared with the default set of the container runtimes when the Pod does not drop `ALL` |
| Images with a user name | An image that names its user instead of a numeric ID cannot be restored unless the Pod sets `runAsUser`. The kubelet cannot resolve the name before the restore |
| Environment event | Also lists variables that the captured process has and the Pod does not set |
| Job replacements | Held back while the capture of an ended Pod is still being uploaded. A checkpoint is used again if the Pod that was created for it never started |
| Destination messages | Name the host from the configuration or redirect. If a registry redirects to a literal address, that address is the host |
| Archive endpoint | Sends the headers before the first content arrives, so that clients do not time out on slow stores |
| `kubectl checkpoint` | Polls the checkpoint while it waits, which needs only `get` |
| Node e2e API server | Allows stores on `127.0.0.1` when the gate is on, because the tests run a registry in the test process |

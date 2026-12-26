# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Decisions were made without a reviewer available. Those marked **[sign-off]** set user-visible policy or carry real risk and should be confirmed in API/KEP review. Findings marked "in repo" were read from this checkout.

## R1. Built-in API, not a CRD

- **Decision**: New built-in group `checkpoint.k8s.io/v1alpha1` in `staging/src/k8s.io/api/checkpoint/v1alpha1`, served by kube-apiserver. `restoreFrom` is a new field on `core/v1` `Container`.
- **Rationale**: The archive download is a streaming subresource, node access needs the Node authorizer, and forensic holds need field-level authorization that cannot be switched off. CRDs offer none of these. The group name matches the annotation and finalizer names fixed by the spec.
- **Alternatives considered**: CRDs plus an aggregated API server (extra deployment, no Node authorizer integration); adding to `core/v1` (new kinds no longer go there).

## R2. Release and feature gate prerequisite

- **Finding (in repo)**: `DefaultKubeBinaryVersion` is `1.38`. A gate whose first version is 1.39 is `PreAlpha` at 1.38 and cannot be enabled (`featuregate/feature_gate.go`), and kinds introduced in 1.39 are removed from serving (`pkg/server/deleted_kinds.go`).
- **Decision**: `ContainerCheckpointAPI` is registered as `{1.39, Alpha, false}` with a dependency on `ContainerCheckpoint`; types use `introduced=1.39`. The work sits on top of the normal release-cycle bump of `DefaultKubeBinaryVersion` to 1.39. If that bump is not on the base branch when implementation starts, make it as a separate first commit (precedent: `493c07fbc33`) and drop it on rebase.
- **Alternatives considered**: Registering at 1.38 would misstate the release and add an alpha API to a release already at rc.0.

## R3. Component split

- **Decision**:

  | Component | Responsibility |
  |---|---|
  | kube-apiserver | Validation, purpose and hold authorization, download streaming, node scoping |
  | kube-controller-manager, `container-checkpoint-controller` | Assignment, serialisation per container, timeouts, imports, TTL, holds, archive deletion |
  | kube-controller-manager, `checkpoint-store-controller` | Probes, `Ready`, default election, store and Secret protection, policy publication |
  | kubelet | Opt-out check, capture, upload, archive cache, sharing check, preflight, restore |
  | Job controller | Creates migration checkpoints, wires replacements |
  | kubectl | `kubectl checkpoint` |

- **Rationale**: Data stays off the control plane except for imports and downloads, which have no natural node. Captures upload straight from the node.

## R4. Assignment and node protocol

- **Decision**: The controller resolves Pod to UID and node and writes `status.nodeName`, `status.podUID`, `status.store` and `status.destination`. The kubelet watches `containercheckpoints` with field selector `status.nodeName=<self>`, the same pattern the pod certificate manager uses with `spec.nodeName`. From then on the kubelet owns the phase until it is terminal.
- **Serialisation (FR-006)**: The controller assigns at most one non-terminal checkpoint per (Pod UID, container), from a queue keyed by Pod UID. The kubelet repeats the check locally, because the controller's cache can be stale. A per-node semaphore (default 2) bounds concurrency; `Migration` goes first, then `Forensic`, then `Diagnostic`.
- **Liveness (FR-008)**: The kubelet refreshes `status.lastHeartbeatTime` every 30 s for queued and running work. The controller fails work with no heartbeat for 5 minutes (`NodeUnresponsive`), and fails immediately if the node does not declare capture support (`NodeNotSupported`). Capture has a 15-minute CRI timeout; an upload with no bytes accepted for 2 minutes fails (`UploadStalled`).
- **Alternatives considered**: Controller calling the kubelet's `/checkpoint` endpoint: it needs `nodes/checkpoint`, has no progress, and ignores the opt-out.

## R5. Opt-out enforcement

- **Decision**: Immediately before the CRI call the kubelet does a **live GET** of the Pod (not the informer cache), compares UID, and evaluates `checkpoint.k8s.io/policy`. Any present value, including empty, means `Never`. The controller also checks early for fast feedback.
- **Stickiness**: Once the key is present, it cannot be removed, and its value can change only to `Never`. This is enforced in `ValidatePodUpdate` **and** `ValidatePodStatusUpdate`, since `pods/status` can also change annotations.
- **Race**: An annotation added after the live GET returns does not stop that capture. The spec only requires the state before capture starts.

## R6. Capture files and disk safety

- **Finding (in repo)**: The existing endpoint writes to `<kubelet-root>/checkpoints` (mode 0700) and never cleans up. CRI `CheckpointContainerRequest` has no size limit.
- **Decision**: Use a separate root, `<kubelet-root>/container-checkpoints/{captures,cache}`, mode 0700, so clean-up never touches files from the existing endpoint. Before capture, require free space above the eviction threshold plus an estimate (container memory working set + writable layer). During capture, poll file size and free space every second and cancel on breach. A state file per capture (UID, phase, digest) drives restart recovery.
- **Restart**: A capture interrupted during `Capturing` fails with `KubeletRestarted`. One interrupted during `Uploading` is re-uploaded if the state file has a digest and the file still matches; otherwise it fails. Unknown files in `captures/` are removed at start-up.
- **Limit**: Runtime scratch space is outside the kubelet's control. The CRI contract asks runtimes to stop on cancellation and clean up; the preflight margin is the backstop.

## R7. Registry client: small in-tree package

- **Finding (in repo)**: No OCI push/pull client is vendored; `go-digest` and `image-spec` are present as indirect dependencies.
- **Decision**: Write `pkg/containercheckpoint/registry` on `net/http`, covering only what is used: ping, token flow, blob upload/HEAD/GET, manifest PUT/GET/HEAD/DELETE. Promote `go-digest` and `image-spec` to direct dependencies through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- **Rationale**: FR-016 to FR-020 need control of every dial, redirect, realm and error string. General clients hide exactly those points, and a new dependency in k/k is costly.
- **Alternatives considered**: `oras-go`, `go-containerregistry`, containerd remotes.

## R8. Archive format

- **Decision**: One OCI image manifest per archive: `artifactType: application/vnd.k8s.container.checkpoint.v1`, empty config, exactly one layer containing the runtime's file byte for byte. The manifest carries the checkpoint UID as an annotation, so two checkpoints never share a manifest digest. The tag is the UID.
- **Two digests**: `status.archive.reference` pins the **manifest**; `status.archive.digest` is the **archive file** digest, so users can check a download with `sha256sum`.
- **Commit point**: The manifest is pushed last, after a live check that the checkpoint is still active. Blobs without a manifest are left to registry garbage collection.
- **Location**: Namespace stores use `<repository>`. The default store uses `<repository>/<namespace>/<namespace UID>`. The UID stops a recreated namespace from importing archives of its predecessor (SC-008).
- **Imports** may use this artifact type, or a single tar layer whose content has the standard checkpoint entries. See [contracts/registry-and-network.md](./contracts/registry-and-network.md).

## R9. Imports are streamed through the controller

- **Decision**: The controller checks the manifest against its pinned digest, then streams the layer once: hashing it, counting bytes against the limit, and parsing bounded metadata. Nothing is written to disk. Two workers, separate from the other queues.
- **Rationale**: FR-012 requires the digest to be verified, and archive metadata can be anywhere in the tar. Trusting registry headers would not verify content.
- **Cost**: One full download per import through the controller-manager's network. Accepted for Alpha; delegating to a node is a Beta option.

## R10. Outbound network policy

- **Decision**: One dialer in `pkg/containercheckpoint/egress`, used by all three components. It checks the **resolved IP in `net.Dialer.Control`**, i.e. the address actually connected to, so DNS rebinding cannot bypass it.
  - Never allowed: loopback, link-local, unspecified, multicast, and known metadata addresses outside those ranges (e.g. `168.63.129.16`, `fd00:ec2::254`).
  - Denied unless an operator CIDR allows it: RFC 1918, ULA, CGNAT, other special-purpose ranges, and cluster networks.
  - IPv4-mapped, NAT64 and 6to4 addresses are unwrapped first.
  - Redirects: HTTPS only, at most 5, credentials dropped on host change.
  - Ambient `HTTP(S)_PROXY` is ignored, because through a proxy the real destination cannot be checked. **[sign-off]** Proxy-only clusters are unsupported in Alpha.
- **Public cluster networks**: Private ranges are denied outright, but clusters may use public addresses for nodes, Pods or Services, and a kubelet cannot list other nodes. The store controller therefore publishes the extra denied CIDRs (from Nodes, ServiceCIDRs and API server endpoints) in ConfigMap `kube-system/container-checkpoint-policy`. Only entries not already denied are written, so it is normally tiny.
- **Same ConfigMap** carries the allowed CIDRs and the maximum archive size, so the operator sets them once. Nodes read it through a Role bound to `system:nodes` for that one name. If it is missing or invalid, transfers fail closed (`PolicyUnavailable`).
- **Interpretation**: FR-018 says "unless explicitly allowed". Loopback, link-local and metadata stay blocked even then; no registry legitimately lives there.
- **Alternatives considered**: Per-component flags (three copies that drift); resolving first and then checking (bypassable).

## R11. Credentials

- **Decision**: Parse `kubernetes.io/dockerconfigjson` and select the entry whose host and port **exactly** equal the endpoint's. Do not use the kubelet keyring, whose wildcard and path-prefix matching is broader than FR-016 allows. Secrets are read live, never through a cluster-wide informer.
- **Residual risk [sign-off]**: A node performing a default-store transfer can read the default store's credentials, so a compromised node could reach other archives in that store. Mitigations: access lasts only while a transfer or bound restoring Pod exists. Handing nodes repository-scoped short-lived tokens is a Beta item.

## R12. Protecting credentials during namespace deletion

- **Problem**: Namespace deletion removes the Secret, store and checkpoints in no particular order. Without the Secret, archives cannot be deleted (FR-040).
- **Decision**: Stores carry a protection finalizer. The store controller also puts a finalizer on the referenced Secret. If the Secret is deleted while its namespace is **not** terminating (rotation by delete and recreate), the finalizer is removed at the next probe; if the namespace is terminating, it stays until no checkpoint needs the store.
- **Cost**: The controller needs `get`/`update` on Secrets cluster-wide. See Complexity Tracking in the plan.
- **Stuck case**: If the registry is gone for good, the namespace stays `Terminating` with a condition explaining why. An operator can remove the archive finalizer to accept the orphan.

## R13. Purpose and hold authorization live in the registry strategy

- **Decision**: Custom verbs on `containercheckpoints`: `forensic`, `migrate`, `release-hold`. They are checked in the storage strategy with an injected authorizer, as `podcertificaterequest` does for `sign`. Time and phase rules for holds are plain validation and apply to everyone, including cluster admins.
- **Rationale**: Admission plugins can be disabled; these rules must not be.
- **Bound**: `retainUntil` may be at most 10 years ahead, since a mistaken value cannot be shortened by anyone.
- **Deletion during capture**: Deleting a `Forensic` checkpoint does not cancel it. Otherwise the investigated team could race the capture.
- **At expiry [sign-off]**: The hold is released. If deletion was already requested it completes; otherwise the record stays and can be deleted normally. The spec does not ask for automatic destruction of evidence, so the plan does not add it.

## R14. Download streaming

- **Finding (in repo)**: `responsewriters.StreamObject` ignores the `io.Copy` error, so a `ResourceStreamer` such as pod logs ends **cleanly** after a failure. `WithPanicRecovery` also swallows `http.ErrAbortHandler` and returns normally. Neither can signal a digest mismatch.
- **Decision**: `containercheckpoints/archive` is a `rest.Connecter` (GET) that sets `Content-Length` and a digest header, hashes while streaming, and **withholds the final chunk until the digest matches**. On mismatch it stops short of `Content-Length`, which clients detect as an unexpected EOF. `kubectl` verifies the digest again.
- **Bounds (FR-043)**: `archive` is added to the long-running subresources, which exempts it from the request timeout **and** from priority and fairness. The handler therefore has its own limits per API server: 8 in total and 2 per user, answering `429` with `Retry-After`.
- **Alternatives considered**: Redirecting to a signed registry URL (needs registry access, not portable); proxying through a node.

## R15. Restore needs a CRI addition

- **Finding (in repo)**: `RestorePod` restores whole sandboxes. `CreateContainerRequest` has no restore source.
- **Decision**: Add `ContainerRestoreSource restore` to `CreateContainerRequest`, `bool restored` to the response, and `container_restore` to `RuntimeHandlerFeatures`. The handler may set the feature **only if** it enforces the limits on the restored processes. See [contracts/cri.md](./contracts/cri.md).
- **Why the response bit**: An older runtime silently ignores unknown request fields and would cold-start, which FR-033 forbids. The kubelet requires both the feature and `restored=true` before calling `StartContainer`.
- **External risk**: No runtime implements this yet. Until one does, nodes do not declare the feature and restoring Pods stay unscheduled. The kubelet side is testable with the fake runtime and `test/e2e_node/criproxy`.
- **To verify**: Some runtimes can already restore when `image:` points at a checkpoint image. That path is outside this API and this feature does not close it. Raise it with runtime maintainers, since it could bypass FR-024 to FR-027.

## R16. Two-layer restore enforcement

- **Decision**: (1) **Kubelet preflight** compares the archive's described configuration with the generated `ContainerConfig` to give precise `RestoreFailed` messages and `RestoreSettingsDiffer` events. (2) **Runtime enforcement** is authoritative and checks the actual process state. Preflight is never treated as proof, because the description can be forged.
- **Parsing (FR-013)**: Go `archive/tar`, header walk only, no extraction, fixed list of metadata names, 4 MiB per file, entry-count limit, unknown JSON ignored. Environment differences are reported by **name only**.

## R17. Restore flow in the kubelet

- **Decision**: In `startContainer`, after the image pull and before `CreateContainer`: live GET of the checkpoint, sharing check, `Completed` check, image match, archive from cache or pull, digest check, preflight, create with `restore`.
  - The digest is recomputed on every use, including cache hits. This costs a few seconds for 3 GiB.
  - Pulls are deduplicated per digest. The cache is trimmed by size and age and joins the eviction manager's disk reclaim functions.
  - Not found, not shared, and forbidden all produce the same waiting reason and message.
  - Waiting containers retry through the normal Pod sync backoff.

## R18. Keeping restoring Pods off incapable nodes

- **Finding (in repo)**: `NodeDeclaredFeatures` is GA. The scheduler and current kubelets enforce it, but its admission plugin only checks Pod **updates**. A Pod created with `nodeName` set, or bound directly, could reach an older kubelet that ignores `restoreFrom` and cold-starts.
- **Decision**: Add `ContainerCheckpoint` (capture) and `ContainerRestore` (restore) declared features, plus a static participation setting. Extend the `NodeDeclaredFeatures` admission plugin to check Pods that use `restoreFrom` on create with `nodeName` and on `pods/binding`.

## R19. Migration for Jobs

- **Decision**: `Job.spec.disruptionCheckpoint: {containerName, storeName}`; absent means off.
  1. The Job controller marks the Pods of opted-in Jobs with an annotation.
  2. When a marked Pod has `DisruptionTarget=True` with reason `TerminationByKubelet`, `DeletionByTaintManager` or `EvictionByEvictionAPI`, the Job controller creates a `Migration` checkpoint owned by the Job. Scheduler preemption is not node-initiated and is excluded.
  3. The kubelet, when killing such a container, first waits for the capture, before `preStop`. The wait consumes the grace period, keeps a reserve of `min(10s, grace/3)`, and gives up after 10 s if no checkpoint is assigned.
  4. The Job controller holds back the replacement while the attempt is unresolved, then sets `restoreFrom` if it completed.
- **Stop with SIGKILL**: After a successful migration the container is stopped with zero grace. With SIGTERM a trainer may exit 0, the Pod would count as `Succeeded`, and the Job would never resume. SIGKILL also avoids side effects after the captured state.
- **One use per checkpoint**: Each migration checkpoint is claimed by one replacement Pod, so non-indexed Jobs do not run the same state twice. If a replacement cannot restore, deleting it yields a normal cold replacement.
- **No in-place restart (FR-003)**: The kubelet writes a marker in the Pod directory and never restarts that container, whatever the restart policy.

## R20. Default store election

- **Decision**: `spec.isDefault` is mutable. The controller reports the effective default through a `Default` condition. The current default keeps its role while marked; otherwise the oldest marked store takes it. A checkpoint records the store it resolved to, so changing the default does not affect existing archives.
- **Alternatives considered**: A fixed object name (cannot be replaced while forensic holds reference it); an admission check (racy).

## R21. Clean-up and shared archives

- **Decision**: Archives are deleted by manifest digest, with backoff up to 5 minutes and a condition explaining the wait. If an import references the same digest, deletion **waits** (`ArchiveInUse`), because imports never delete archives and skipping it would orphan the archive. For failed captures the controller resolves the UID tag and removes anything left.
- **Registry limits**: Registries that refuse deletion surface `DeletionNotSupported`.

## R22. PRD metrics

- **Finding**: FR-053 refers to PRD §10, but the PRD is not in the repository.
- **Decision**: Propose the metrics in [contracts/configuration-and-observability.md](./contracts/configuration-and-observability.md). **[sign-off]** Compare them with PRD §10 before implementation.

## R23. Testing without a capable runtime or public registry

- **Finding (in repo)**: agnhost's `fakeregistryserver` is pull-only.
- **Decision**: Add an in-process TLS registry fake with push, delete, token auth and fault injection under `pkg/containercheckpoint/registry/testing`. Tests inject an egress policy that permits loopback; production code has no such switch. Restore is tested with the fake CRI and criproxy, and end to end once a runtime supports it.

## Sign-off status

No KEP or tracking PR exists yet, and nobody was available to approve anything during implementation. This list is meant to be copied there. "Open" means implemented as the spec describes, but not approved.

| Item | Needs approval from | Where it is implemented | Status |
|---|---|---|---|
| D1 `Never` applies to every purpose | PRD owner | `pkg/containercheckpoint/policy`, `pkg/apis/core/validation` | Open |
| D2 `view` cannot download archives | PRD owner, SIG Auth | `bootstrappolicy/policy.go` | Open |
| D3 Checkpoints list the namespaces that may restore | PRD owner | node authorizer, kubelet restore | Open, **before the restore change (T077) merges** |
| D4 The admitted Pod is the limit for restored processes | PRD owner, SIG Node | `pkg/containercheckpoint/archive`, kuberuntime | Open, **before the restore change (T077) merges** |
| D5 No registry content in messages | PRD owner | `registry`, `safetext` | Open |
| D6 Destination limits on every hop | PRD owner, SIG Auth | `egress` | Open |
| D7 Holds can only be extended | PRD owner | checkpoint strategy | Open, **before the hold change (T086) merges** |
| D8 Forensic captures use the default store only | PRD owner | validation | Open |
| D9 One permission per purpose | PRD owner, SIG Auth | checkpoint strategy | Open |
| D10 Imported archives are never deleted | PRD owner | checkpoint controller | Open |
| D11 Imports are confined to the namespace's area | PRD owner | checkpoint controller | Open |
| D12 Differences in the environment are reported | PRD owner | kubelet restore | Open |
| R10 Clusters that only reach registries through a proxy are unsupported | KEP reviewers | `egress` | Open |
| R11 Nodes can read the default store's credentials during a transfer | KEP reviewers, SIG Auth | node authorizer | Open |
| R13 At expiry, holds end but evidence is not deleted | PRD owner | checkpoint controller | Open |
| R22 Metrics compared with PRD §10 | PRD owner | see R22 | Open: the PRD is not in this repository, so **no match is claimed**. No label value is controlled by tenants: all come from fixed lists, and purposes outside of the list are reported as `Other` |
| T057 Agreement of the CRI maintainers with the new fields | SIG Node | `cri-api` | Open |
| Exceptions to the API rules for the names in `ContainerCheckpointControllerConfiguration` | API reviewers | `api/api-rules/violation_exceptions.list` | Open. The package has no JSON tags, so all of its types need them |

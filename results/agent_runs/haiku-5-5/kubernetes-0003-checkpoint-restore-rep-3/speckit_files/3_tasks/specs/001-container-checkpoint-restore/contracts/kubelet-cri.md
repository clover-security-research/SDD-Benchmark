# Contract: Kubelet and CRI Boundary

**Feature**: `001-container-checkpoint-restore` | **Research**: [R1, R2](../research.md)

Describes what the new capture and restore paths require from the kubelet, and from the container runtime through CRI. The CRI contract is the one in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. This feature does not change it.

## Capture

Kubelet, for a `ContainerCheckpoint` assigned to its node with `phase: Capturing`:

1. Re-check the policy annotation on the Pod. Refuse with `PolicyNever` if it is present (defense in depth, FR-005).
2. Call CRI `CheckpointContainer` with `container_id` and a `location` under the kubelet checkpoints directory (existing behavior in `Kubelet.CheckpointContainer`, `pkg/kubelet/kubelet.go:3797`).
3. Check the archive size against the configured maximum (default 64 GiB). Fail with `ArchiveTooLarge` if it is over (FR-010).
4. Upload the archive to the chosen store. Record the digest and size. Move to `Completed` (FR-008).
5. Remove the node-local copy when the upload attempt ends, whether it succeeded or failed (FR-009).
6. For `purpose: Migration`, stop the container after the upload finishes so the Pod can be evicted (FR-004). For `Diagnostic` and `Forensic`, the container keeps running (FR-003).

The existing `/checkpoint` node endpoint and its `nodes/checkpoint` authorization are not changed (FR-044, SC-010).

## Restore

Kubelet, for a container with `restoreFrom` in a Pod scheduled to its node:

1. Resolve the referenced `ContainerCheckpoint`. Wait with `CheckpointNotReady` or `CheckpointNotFound` as appropriate (FR-024).
2. Fetch the archive once per node per digest into the node-local cache. Reuse it for later restores (FR-030).
3. Build `RestorePodRequest` (research R2, pod-scoped):
   - `checkpoint_path`: the cached archive directory.
   - `config`: the Pod sandbox configuration, with node-local updates only (new Pod UID, cgroup parent, log directory). The kubelet re-checks that the live Pod spec matches `status.checkpointedPodTemplate` (contract in the proto, line ~2492).
   - `runtime_handler`: the Pod's runtime class handler, empty for default.
   - `container_configs`: one entry per container in the checkpoint, with names matching exactly.
4. On success, call `StartContainer` for each returned container ID after pre-start hooks (proto contract).
5. Emit `RestoreSettingsDiffer` on the Pod when the restoring container's security settings differ from the archive. Continue to start (FR-027).
6. On any failure, the container fails with `RestoreFailed`. The kubelet must not start a cold container from the image in its place (FR-029). The runtime removes partial sandboxes and containers on error, per the CRI contract.

## Required runtime behavior

- Checkpoint and restore plugins are installed on nodes that run restores (spec Dependencies).
- containerd 2.0 or later, or CRI-O 1.25 or later (FR-012).
- `CheckpointPod` with a subset of a Pod's containers is accepted, and the runtime keeps the other containers running. Unverified: see research R8.

## Failure handling

| Condition | Kubelet action | Checkpoint or container result |
|---|---|---|
| Runtime returns error during capture | Remove partial artifacts, report | `Failed` with the runtime's message |
| Container exits during capture | Stop, report | `Failed`, `ContainerExited` |
| Pod deleted during capture | Stop, report | `Failed`, `PodGone` |
| Node unreachable during capture | Controller times out after 10 minutes without progress | `Failed`, `NodeUnavailable` (Edge Cases) |
| Restore config mismatch with Pod spec | Refuse before calling runtime | Container `RestoreFailed` |

## Compatibility

- No change to CRI protos. No change to `CheckpointContainer` semantics.
- The restore path depends on `RestorePod`, which the kubelet does not call today. Its client and metrics wrappers already exist (research R2).

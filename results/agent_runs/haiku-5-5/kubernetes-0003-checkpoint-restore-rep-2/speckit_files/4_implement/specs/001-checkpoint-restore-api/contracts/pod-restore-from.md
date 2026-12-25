# Contract: `Container.restoreFrom` (Pod spec) and the restore path

**Gate**: `ContainerCheckpointAPI`. Data model: [data-model.md](../data-model.md#pod-spec-addition-containerrestorefrom).

## Pod spec

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: trainer-restored
  namespace: match-prod
spec:
  containers:
  - name: trainer
    image: registry.example.com/team/trainer:1.4   # still required (FR-024)
    restoreFrom:
      name: trainer-warm-1
      namespace: match-staging                      # optional; default = Pod namespace
    env: [...]                                      # from this Pod (FR-029)
    volumeMounts: [...]                             # from this Pod (FR-029)
```

Deployment template: the same `restoreFrom` under `spec.template.spec.containers[*]` (FR-023). Scaling the Deployment restores every replica from the same checkpoint (US2 scenario 2).

## Kubelet behaviour

| Condition | Container state | Pod event / reason |
|-----------|-----------------|--------------------|
| Checkpoint not `Completed` | `Waiting`, reason `ContainerCreating`, message `CheckpointNotReady` (FR-025) | none, retried |
| Checkpoint `Completed`, archive fetched and cached | restore via CRI `CreateContainer` with the restore source | `Restored` (FR-032) |
| Pod spec security settings differ from the archive | restore continues with archive settings | `RestoreSettingsDiffer` (FR-028) |
| Restore fails for any reason, including runtime format mismatch | `Waiting` or `Terminated` with reason `RestoreFailed` | `RestoreFailed` (FR-030, FR-032). No cold start. |
| Archive missing in store | `RestoreFailed` | `RestoreFailed`, message names the missing archive (edge case) |

## Authorization

- Creating a Pod that references a checkpoint needs only Pod create (FR-026). No check on the checkpoint's namespace. Flagged for sig-auth review (spec Assumptions).
- The kubelet fetches the archive through the node-level credential path in research D4. Nodes do not gain read access to arbitrary Secrets.

## Validation

- `restoreFrom` is valid on `containers` in `PodSpec` and in templates (FR-023).
- Rejected on `initContainers` and `ephemeralContainers` (not in scope for Alpha).
- Name must be a valid object name. Namespace, when set, must be a valid namespace name.

## CRI extension (kubelet to runtime)

New typed field on `runtime.v1.ContainerConfig` in `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`:

```proto
// Restore source for a container that starts from a checkpoint archive
// instead of the image entry point. Empty for normal containers.
CheckpointRestoreSource restore_from = <next free field number>;

message CheckpointRestoreSource {
    // Local path of the archive, already fetched by the kubelet and keyed by digest.
    string archive_path = 1;
    // Digest of the archive, used by the runtime to verify the file it is given.
    string digest = 2;
}
```

Rules:
- The runtime must restore the archive state in `CreateContainer` and must not fall back to the image entry point. On failure it returns an error, which the kubelet maps to `RestoreFailed`.
- The `image` in `ContainerConfig` is still set, for image identity and the summary.
- Field number is assigned at implementation time from the next free number in `ContainerConfig`.
- This is an external dependency. containerd 2.x and CRI-O 1.25+ must implement it (spec Assumptions). Confirm before Phase E.

## Capture (existing RPC, extended use)

`CheckpointContainer(container_id, location, timeout)` already exists. The kubelet writes to the node-local staging path. Upload to the store happens after the RPC returns. No change to the RPC shape.

## Node endpoint (unchanged)

The node endpoint `/checkpoint/{ns}/{pod}/{container}` and its `nodes/checkpoint` authorization are not changed (spec Assumptions, FR-050, SC-012).

# Contract: Pod fields, kubelet behaviour and CRI

Covers FR-004 – FR-008, FR-020 – FR-027, FR-048. Reasoning: [research.md](../research.md) R6, R7, R9, R11 – R13.

## core/v1

```yaml
spec:
  containers:
  - name: server
    image: registry.example.com/match:v12
    restoreFrom:
      name: match-warm
      namespace: match-staging   # optional; defaults to the Pod's namespace
```

| Rule | Where |
|---|---|
| `name` is a DNS subdomain; `namespace`, if set, a DNS label | `pkg/apis/core/validation` |
| Allowed on `containers` and `initContainers`; rejected on `ephemeralContainers` | validation |
| Immutable after creation | validation |
| Dropped on create when the gate is off; preserved on update if already present | `pkg/api/pod/util.go` |
| Annotation `checkpoint.k8s.io/policy` accepts only `Never` | validation |
| A Pod with any `restoreFrom` requires node declared feature `ContainerCheckpointAPI` | `staging/src/k8s.io/component-helpers/nodedeclaredfeatures/features/containercheckpointapi` |

Works unchanged in any Pod template (Deployment, StatefulSet, Job, …).

## batch/v1

```yaml
spec:
  checkpointOnEviction:
    containerName: trainer
    storeRef: {kind: CheckpointStore, name: team-registry}   # optional
```

Immutable. With `ContainerCheckpointAPI` + `EvictionRequestAPI`: the Job controller adds eviction responder `checkpoint.k8s.io/migrator` to its Pods, ordered ahead of the built-in imperative evictor, and sets `restoreFrom` on `containerName` of a replacement Pod when an unconsumed `Completed` `Migration` checkpoint labelled for the Job (and completion index) exists. A checkpoint is consumed once any Pod of the Job references it.

## Kubelet: capture

Trigger: a `ContainerCheckpoint` with `status.nodeName == self`, phase `Pending`, seen through a field-selector-scoped informer.

| Step | Failure → phase `Failed`, reason |
|---|---|
| 1. Pod with `status.podUID` is known and the container is running | `PodGone` / `ContainerNotFound` |
| 2. Pod annotation `checkpoint.k8s.io/policy: Never` (read now, from the kubelet's Pod) | `PolicyNever` — nothing is created on disk |
| 3. Tenant store and no egress `clusterCIDRs` configured | `TenantStoreEgressNotConfigured` |
| 4. Free-space check | `InsufficientDisk` |
| 5. Phase `Capturing`; CRI `CheckpointContainer` to the scratch path (container keeps running) | `CaptureFailed` |
| 6. Size ≤ maximum | `ArchiveTooLarge` |
| 7. Phase `Uploading`; push blob + manifest to `status.archive.repository`; verify digest | `UploadFailed` / `EndpointNotAllowed` |
| 8. Phase `Completed` with `archive`, `summary`, times; events `Captured`, `Uploaded` | |
| 9. `Migration` only: terminate the Pod (target container first), phase `Failed`, reason `Migrated`, `DisruptionTarget` condition | |

The scratch file is removed after step 7 and on every failure. Failures before step 9 never stop the container. One capture per container at a time.

With the gate on, the legacy `/checkpoint` endpoint returns `403` for Pods annotated `Never`; otherwise it is unchanged.

## Kubelet: restore

In `startContainer`, for a container with `restoreFrom`, before `CreateContainer`:

| Step | Outcome on failure |
|---|---|
| 1. Gate on, node participating, runtime advertises `container_restore` | `RestoreFailed` |
| 2. Live `GET` of the checkpoint | `403` → Waiting `CheckpointNotPermitted`; `404` → Waiting `CheckpointNotReady` |
| 3. Phase is `Completed` (and purpose is not `Forensic`) | Waiting `CheckpointNotReady` (`CheckpointNotPermitted` for forensic) |
| 4. Fetch archive to the digest cache (or reuse a verified cached copy); verify digest and size | `RestoreFailed` |
| 5. Pull image and build `ContainerConfig` exactly as for a cold start; set `restore` | as today |
| 6. `CreateContainer`; `FAILED_PRECONDITION` means settings differ | `RestoreFailed` + event `RestoreSettingsDiffer` (message escaped, ≤ 1 KiB) |
| 7. `ContainerStatus`: mounts and user equal what was requested | remove container; `RestoreFailed` |
| 8. `StartContainer`; event `Restored` | `RestoreFailed` |

- Steps 2–3 run on every attempt, including restarts and when the archive is cached.
- `RestoreFailed`: `restartPolicy: Always` → container `Waiting{reason: RestoreFailed}`, retried with container back-off. Otherwise → Pod `Failed`, reason `RestoreFailed`.
- No step falls back to starting the image entrypoint.
- Hooks, probes, volumes, env, ServiceAccount token: from the Pod spec, as on a cold start.

## CRI additions (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`)

```proto
message ContainerConfig {
    // ... existing fields ...
    // If set, the runtime creates the container from this configuration
    // exactly as it would without it, then restores the checkpointed process
    // state and root filesystem changes into it instead of preparing the
    // image entrypoint.
    ContainerRestoreConfig restore = <next>;
}

message ContainerRestoreConfig {
    // Absolute path of a checkpoint archive as written by CheckpointContainer.
    // The runtime must not modify or remove it.
    string checkpoint_path = 1;
    // Digest of the archive, already verified by the caller. Informational.
    string archive_digest = 2;
}

message RuntimeFeatures {
    // ... existing fields ...
    // container_restore is true if the runtime honours ContainerConfig.restore
    // with the semantics below.
    bool container_restore = <next>;
}
```

Runtime obligations when `restore` is set:

1. Treat the archive as untrusted input.
2. Build the container's effective configuration (user and groups, capabilities, privileged, seccomp, AppArmor/SELinux, namespaces, mounts, devices, resources) only from `ContainerConfig`, the sandbox and the image.
3. Compare the settings recorded in the archive with that configuration. On any difference fail `CreateContainer` with gRPC `FAILED_PRECONDITION` and a message listing each differing setting. Never apply a recorded setting, and never create a mount that `ContainerConfig.mounts` does not contain.
4. Fail (any other code) if the archive is corrupt, from an incompatible runtime, or needs a missing plugin.
5. A runtime that does not implement this must not set `container_restore` and must reject a request carrying `restore`.

Kubelet: wires the field through `pkg/kubelet/kuberuntime`, `staging/src/k8s.io/cri-client`, the fake runtimes and `test/e2e_node/criproxy`.

# Contract: CRI additions (`k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`)

Rationale: [research R6](../research.md#r6-container-restore-at-the-cri-level). Generated Go bindings are produced with
`hack/update-codegen.sh` / `make update`; never hand-edited.

```proto
message RuntimeFeatures {
    // ... existing fields 1–6 ...
    // container_restore is true if the runtime supports ContainerConfig.restore.
    bool container_restore = 7;
}

message ContainerConfig {
    // ... existing fields ...
    // restore, if set, creates the container from a container checkpoint archive
    // instead of from the image entrypoint. The kubelet has already verified
    // the archive digest and that the archive's recorded runtime settings do
    // not exceed this config. The runtime:
    //  - must read the archive from restore.archive_path and must not modify it;
    //  - must fail CreateContainer if the archive is not a checkpoint it can
    //    restore, if `image` does not match the archive's base image, or if any
    //    setting in this config is incompatible with the archive;
    //  - must never fall back to starting the image entrypoint;
    //  - leaves the container in CREATED state; StartContainer resumes the
    //    restored process.
    // Env, mounts and devices from this config are applied as for any container.
    ContainerRestoreConfig restore = <next>;
}

message ContainerRestoreConfig {
    // Absolute path on the node to the checkpoint tar produced by
    // CheckpointContainer (unmodified runtime output).
    string archive_path = 1;
}
```

Kubelet behaviour:
- `RuntimeFeatures.container_restore == false` → container waits, reason `RestoreFailed`, message
  `runtime "containerd" on node "n1" does not support container restore (RuntimeFeatures.container_restore=false)`.
- `CreateContainer` error → `RestoreFailed` with the runtime error text appended.
- Fake runtime and `remote` test server in `pkg/kubelet/container/testing` and
  `staging/src/k8s.io/cri-api/pkg/apis/testing` implement both fields.

No change to `CheckpointContainer`, `CheckpointPod`, `RestorePod`.

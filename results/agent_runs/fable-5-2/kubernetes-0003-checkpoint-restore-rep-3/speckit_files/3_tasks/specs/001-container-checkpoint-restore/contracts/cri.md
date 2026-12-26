# Contract: CRI additions (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`)

Additive. `api.pb.go` and `api_grpc.pb.go` are generated; do not edit them.

## `ContainerConfig.restore`

```proto
message ContainerRestore {
    // Absolute path of a checkpoint archive on the node, as produced by
    // CheckpointContainer. The runtime must not modify or remove it.
    string checkpoint_path = 1;
}

message ContainerConfig {
    // ...
    // If set, CreateContainer creates the container from this checkpoint instead
    // of from the image's entrypoint.
    ContainerRestore restore = 19;
}
```

Runtime obligations when `restore` is set:

1. The `ContainerConfig` and the sandbox are authoritative for: process credentials, capabilities, privileged mode, `no_new_privs`, seccomp, AppArmor, SELinux, namespace options, mounts, devices, environment, resources, labels, annotations, log path.
2. The runtime must fail `CreateContainer` if it cannot restore the process under exactly those settings. It must not fall back to settings recorded in the archive.
3. The runtime must not create any mount or device that is not in the `ContainerConfig`, whatever the archive records.
4. The runtime must fail if it cannot restore the archive at all (format, CRIU or kernel incompatibility). It must not start the image's entrypoint instead.
5. On failure nothing from the archive may be left running.
6. `image` is still set and names the image the Pod declares; the runtime uses it for the root filesystem base as its checkpoint format requires.

## `RuntimeFeatures.container_restore`

```proto
message RuntimeFeatures {
    // ...
    // container_restore is set to true if the runtime honours ContainerConfig.restore.
    bool container_restore = <next free number>;
}
```

The kubelet sets `restore` only when the runtime reports this. Without it, a `restoreFrom` container fails with `RestoreFailed`.

## Existing RPC used for capture

`CheckpointContainer(container_id, location, timeout)`, unchanged. The kubelet passes a `location` inside `checkpoints/api/<checkpoint-uid>/` under its root directory.

## Not used

`CheckpointPod` and `RestorePod` are not called by this feature.

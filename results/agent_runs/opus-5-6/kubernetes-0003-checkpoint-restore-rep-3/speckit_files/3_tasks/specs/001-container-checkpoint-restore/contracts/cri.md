# Contract: CRI additions

File: `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. Field numbers are the next free ones at implementation time.

```protobuf
message CreateContainerRequest {
    // existing fields 1-3
    // If set, the container is restored from a checkpoint instead of starting
    // its entrypoint. Only sent when RuntimeHandlerFeatures.container_restore
    // is true for the sandbox's handler.
    ContainerRestoreSource restore = 4;
}

message ContainerRestoreSource {
    // Absolute path to an archive written by CheckpointContainer, possibly by
    // another runtime. Read-only. The content is untrusted.
    string archive_path = 1;
}

message CreateContainerResponse {
    // existing field 1
    // Must be true if and only if the request's restore source was honoured.
    bool restored = 2;
}

message RuntimeHandlerFeatures {
    // existing fields 1-3
    // The handler implements restore and guarantees every rule below.
    bool container_restore = 4;
}
```

## Rules for a runtime that sets `container_restore`

1. `ContainerConfig` in the request is the **only** source of mounts, devices, namespaces, cgroups, labels, logging and security settings. Paths and settings recorded in the archive are never applied.
2. Before any restored process runs, the runtime checks the **process state** in the archive (not only its descriptive JSON) and fails if a process has:
   - UIDs, GIDs or supplementary groups other than those a normal start would give it;
   - capabilities in any set beyond those of the config;
   - `no_new_privs` unset where the config requires it;
   - a seccomp, AppArmor or SELinux state weaker than or different from the config;
   - open files, mounts or namespaces outside the container.
3. The limits are applied by the kernel to the restored processes, not only compared.
4. A mount point the archive needs and the config does not provide is an error naming that path.
5. No process of the archive runs before `StartContainer`. On any error the runtime leaves no process, mount or container behind, and never starts the image entrypoint.
6. The archive is parsed defensively: bounded sizes, no writes outside the container's own directories.

A runtime that cannot guarantee these must report `false`.

## Errors

| gRPC code | Meaning | Kubelet message prefix |
|---|---|---|
| `PERMISSION_DENIED` | Archive exceeds the container's limits | `archive requires <setting>` |
| `FAILED_PRECONDITION` | Incompatible runtime, kernel, CPU or missing mount | `archive is not compatible` |
| `INVALID_ARGUMENT` | Malformed archive | `archive is invalid` |
| `UNIMPLEMENTED` | Not supported | `runtime does not support restore` |

All map to `RestoreFailed`. The kubelet truncates messages to 1 KiB and strips control characters.

## Kubelet obligations

- Check `container_restore` for the Pod's handler before every restore; never send `restore` otherwise.
- If `restored` is false, remove the container and report `RestoreFailed`.
- `CheckpointContainer` is unchanged. Migration calls `StopContainer` with timeout 0 after the `Completed` status has been stored.

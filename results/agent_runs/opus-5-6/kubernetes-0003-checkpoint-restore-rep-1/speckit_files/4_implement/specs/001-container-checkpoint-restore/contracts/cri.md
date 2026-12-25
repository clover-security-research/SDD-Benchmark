# Contract: CRI

File: `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. All changes are additive. Field numbers are chosen at implementation.

```protobuf
// RestoreContainer creates a container in an existing sandbox from a
// checkpoint archive. On success the container is CREATED and no restored
// process has executed; the caller then calls StartContainer. On error the
// runtime must remove everything the call created. The caller must set a
// deadline.
rpc RestoreContainer(RestoreContainerRequest) returns (RestoreContainerResponse) {}

message RestoreContainerRequest {
    string pod_sandbox_id = 1;
    // Authoritative for every setting in RestoredSettings.
    ContainerConfig config = 2;
    PodSandboxConfig sandbox_config = 3;
    // Absolute path to the archive. Untrusted input. Must not be modified.
    string checkpoint_path = 4;
    // Limit on data expanded from the archive. Must be > 0.
    int64 max_expanded_bytes = 5;
}

message RestoreContainerResponse {
    string container_id = 1;
    // Derived from the process images of all restored tasks, not from
    // descriptive metadata in the archive. Must be set.
    RestoredSettings settings = 2;
}

// The widest value over all tasks. A setting the runtime cannot determine is
// listed in `undetermined`, never left at its default.
message RestoredSettings {
    repeated int64 uids = 1;                  // real, effective, saved, filesystem
    repeated int64 gids = 2;                  // the same, and supplementary groups
    repeated string capabilities = 3;         // union of all five sets
    bool no_new_privs = 4;                    // true only if set on every task
    SecurityProfile seccomp = 5;
    SecurityProfile apparmor = 6;
    SELinuxOption selinux_options = 7;
    repeated string shared_host_namespaces = 8; // for example "network" or "pid"
    repeated string device_paths = 9;
    repeated string mount_destinations = 10;
    uint64 memory_bytes = 11;
    repeated string undetermined = 12;
}
```

Other changes:

- `CheckpointContainerRequest.max_archive_size_bytes`: optional limit. The runtime fails and removes partial files when it is exceeded. Zero keeps today's behaviour, which the existing node endpoint continues to use.
- `CheckpointContainer` documentation: the container must be running when the call returns, on success, error or deadline.
- `RuntimeHandlerFeatures.container_checkpoint` and `.container_restore`.

## Runtime obligations for `RestoreContainer`

1. Build the container from `config` alone. Never apply user, capabilities, LSM, seccomp, namespaces, devices, mounts or limits from the archive.
2. Inspect the process images of every task. Fail with `FailedPrecondition` if any needs more than `config` permits or cannot be determined.
3. Fail if a captured mount point is absent from `config.mounts`. Never mount a host path named in the archive.
4. Reject process images that refer to resources outside the container, such as external sockets, inherited descriptors or host devices.
5. Extract without leaving the container's own directories: no absolute paths, `..`, links leading outside, or device nodes.
6. Return `InvalidArgument` for a malformed archive.

## Kubelet obligations

1. Call only if the Pod's runtime handler reports `container_restore`. `Unimplemented` is a restore failure; never call `CreateContainer` instead.
2. Verify the archive digest before passing its path.
3. Compare `settings` with the config it sent, under the rules below. On failure call `RemoveContainer` and do not start.

| Setting | Refuse when |
|---|---|
| UIDs, GIDs, groups | Any value is not in the admitted user, group and supplementary groups |
| Capabilities | Not a subset, unless privileged was admitted |
| `no_new_privs` | False, and the Pod disallows privilege escalation |
| Seccomp, AppArmor, SELinux | Not equal to the admitted profile |
| Host namespaces, devices, mounts | Not a subset |
| Memory | Above the admitted limit |
| Any entry in `undetermined` | Always |

Unset `runAsUser` resolves to the image's user, as `generateContainerConfig` already does. The same comparison code serves tests that enumerate each setting (SC-006).

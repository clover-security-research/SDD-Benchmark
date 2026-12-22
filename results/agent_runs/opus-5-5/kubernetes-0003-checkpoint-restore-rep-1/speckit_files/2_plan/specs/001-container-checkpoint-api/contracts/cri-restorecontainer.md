# Contract: CRI `RestoreContainer` RPC

File: `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`. This is an additive change; field numbers are new.

```proto
service RuntimeService {
    // RestoreContainer creates a container in an existing pod sandbox from a
    // container checkpoint. The caller must set a deadline. On success the
    // returned container is in CREATED state and has not executed the restored
    // process; the caller runs its pre-start hooks and calls StartContainer.
    // On error the runtime must remove anything it created.
    //
    // Process and filesystem state come from the checkpoint. Everything else
    // comes from `config` and is authoritative: mounts, devices, resources,
    // environment, labels, annotations, log path, and all security settings
    // (privileged, capabilities, run_as_*, supplemental groups, seccomp,
    // AppArmor, SELinux, namespace options, no_new_privs, masked/readonly
    // paths). The runtime must never apply a mount source, host path, or
    // security setting recorded in the checkpoint. If the checkpointed process
    // cannot be restored under `config` (e.g. it needs a capability, identity
    // or mount that `config` does not provide), the runtime must fail the
    // request rather than widen any setting.
    rpc RestoreContainer(RestoreContainerRequest) returns (RestoreContainerResponse) {}
}

message RestoreContainerRequest {
    string pod_sandbox_id = 1;
    // Absolute path to a directory holding the extracted checkpoint archive,
    // owned by the caller and readable by the runtime. Must not be modified.
    string checkpoint_path = 2;
    ContainerConfig config = 3;
    PodSandboxConfig sandbox_config = 4;
    // Opaque runtime-specific options. Kubernetes sends an empty map in alpha.
    // The runtime must reject unknown keys.
    map<string, string> options = 5;
}

message RestoreContainerResponse {
    string container_id = 1;
}
```

## Kubelet obligations

1. Verify the archive digest before extraction.
2. Run the privilege pre-check (research R7) before calling the runtime.
3. Generate `config` exactly as for a cold start of the same admitted container.
4. Treat `codes.Unimplemented` as `RestoreFailed` and never fall back to `CreateContainer`.
5. Treat `DeadlineExceeded` as `RestoreFailed: runtime did not restore within <d>`.

The `internalapi.RuntimeService` interface (`staging/src/k8s.io/cri-api/pkg/apis/services.go`), the remote client
(`staging/src/k8s.io/cri-client`), the fake runtime and the instrumented service all gain `RestoreContainer`.

## Runtime conformance (critest, out of tree)

- A restore with a `config` narrower than the checkpoint must fail.
- A restore must not create mounts that are absent from `config`.

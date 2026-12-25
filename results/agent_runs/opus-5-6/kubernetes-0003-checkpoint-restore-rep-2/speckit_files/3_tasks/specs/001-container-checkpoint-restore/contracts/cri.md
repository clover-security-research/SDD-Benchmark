# Contract: Container Runtime Interface

Rationale: [research.md R1](../research.md#r1-how-the-kubelet-asks-a-runtime-to-restore-one-container).

## Capture (existing, unchanged)

`CheckpointContainer(container_id, location, timeout)`. The kubelet always sets a timeout. It watches the output size
and free disk space, and cancels the call when a limit is reached. The container must keep running afterwards.

## Restore (new)

```proto
service RuntimeService {
  // RestoreContainer creates a container in an existing sandbox whose process
  // state comes from an archive written by CheckpointContainer.
  rpc RestoreContainer(RestoreContainerRequest) returns (RestoreContainerResponse) {}
}

message RestoreContainerRequest {
  string pod_sandbox_id = 1;
  ContainerConfig config = 2;           // complete, as for CreateContainer
  PodSandboxConfig sandbox_config = 3;
  string checkpoint_path = 4;           // absolute path of the tar, read-only to the runtime
}

message RestoreContainerResponse {
  string container_id = 1;
}
```

The runtime MUST:

- return the container in CREATED state without having run any archived process; `StartContainer` resumes it;
- use `config` as the authority for mounts, devices, resources, namespaces, labels, annotations, masked and read-only
  paths, and security settings, and never take host paths, annotations or an image reference from the archive;
- use the image already present for `config.image`, without pulling;
- fail if archived credentials, capabilities, LSM labels, `no_new_privs` or **seccomp filters** differ from or exceed
  what `config` produces;
- fail rather than start the image if it cannot restore, and remove anything it created;
- treat the archive as untrusted.

Errors: `Unimplemented` (not supported), `FailedPrecondition` (incompatible CPU, CRIU, or settings), `InvalidArgument`
(malformed archive).

## Legacy fallback

Used only when `RestoreContainer` returns `Unimplemented`: `CreateContainer` with `config.image.image` set to the
archive path and `user_specified_image` unchanged.

| Runtime | Legacy restore |
|---|---|
| containerd 2.0 | Capture only |
| containerd 2.1 - 2.3 | Yes, deprecated |
| containerd `main` after 2026-07-29 | Removed; needs `RestoreContainer` |
| CRI-O | Yes, when CRIU support is enabled |

The kubelet preflight has passed before either call. On the legacy path the kubelet additionally refuses imported
archives for seccomp-confined containers ([R2](../research.md#r2-enforcing-the-pod-is-the-upper-bound-fr-028-sc-005)).

## Files to touch

`api.proto` and generated code, `services.go`, the fake runtime service, `cri-client`, the kubelet's instrumented
services and mocks, and the CRI proxies under `test/e2e_node` and `test/e2e_node_windows`.

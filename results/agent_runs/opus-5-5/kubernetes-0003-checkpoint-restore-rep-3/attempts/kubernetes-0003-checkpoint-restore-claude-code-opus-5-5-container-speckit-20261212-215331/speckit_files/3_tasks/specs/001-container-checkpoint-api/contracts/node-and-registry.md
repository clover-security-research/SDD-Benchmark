# Contract: kubelet behaviour, CRI usage and registry protocol

## Kubelet ↔ API

- Watches `containercheckpoints` with `fieldSelector=status.nodeName=<node>`.
- Owns transitions `Pending→Capturing→Uploading→Completed|Failed` for checkpoints assigned to its node; never writes
  `nodeName` or spec.
- Reads referenced checkpoints for Pods bound to it with `restoreFrom` (authorized by the node graph).
- Reads namespace-store Secrets through the secret manager (graph-authorized).

## Capture sequence (per assigned checkpoint)

| Step | Action | Failure → status |
|---|---|---|
| 1 | Set `phase=Capturing` | — |
| 2 | Look up Pod in pod manager; UID must match `source.pod.uid` if set; Pod Running | `PodGone` / `PodNotRunning` |
| 3 | Re-read `checkpoint.k8s.io/policy` from the current Pod object | `PolicyNever` (nothing written) |
| 4 | Free space on kubelet root fs ≥ estimate | `InsufficientNodeStorage` |
| 5 | CRI `CheckpointContainer{container_id, location=<root>/checkpoint-api/<uid>.tar}` | `RuntimeUnsupported` (Unimplemented / unsupported error; message names runtime + version), `ContainerNotFound`, `CaptureFailed` |
| 6 | `stat` size ≤ `containerCheckpointMaxArchiveSize` | `ArchiveTooLarge` "archive is <n> bytes, limit is <m> bytes" |
| 7 | Set `phase=Uploading`; push layer (streaming SHA-256), config, manifest | `UploadFailed` (after 3 retries, exponential backoff), `DestinationNotAllowed` |
| 8 | Remove local file (also on every failure path, via `defer`) | — |
| 9 | Set `Completed`, archive, summary, `captureTime`, `completionTime`; Event `Captured`, `Uploaded` | — |
| 10 | `Migration` only: stop the container with reason `CheckpointMigrated` | — |

The existing `/checkpoint/{ns}/{pod}/{container}` kubelet endpoint and its `checkpoints` directory are unchanged.
On startup the kubelet removes everything under `<root>/checkpoint-api/`.

## Restore sequence (container with `restoreFrom`)

See R11 in [research.md](../research.md) for the comparison rules.

| Step | Action | Outcome |
|---|---|---|
| 1 | Gate check | waiting `RestoreDisabled` |
| 2 | GET checkpoint | waiting `CheckpointNotFound` / `CheckpointNotShared` / `CheckpointNotReady` |
| 3 | Resolve store + credentials | waiting `StoreNotFound` |
| 4 | Stream layer, read `config.dump`, `spec.dump` only | `RestoreFailed` (`InvalidArchive`/digest) |
| 5 | Compare with kubelet-generated container security config | `RestoreSettingsExceedPod` (all violations listed) / Event `RestoreSettingsDiffer` |
| 6 | Check manifest runtime/arch vs. node | `RestoreFailed` "checkpoint recorded <rt>/<arch>, node has <rt'>/<arch'>" |
| 7 | CRI `PullImage(<reference>)` with store auth | `RestoreFailed` |
| 8 | CRI `CreateContainer` with `image = <reference>` and the normal generated config (env, mounts, SA token from this Pod), then `StartContainer` | `RestoreFailed` with runtime error |
| 9 | Event `Restored` | — |

No step falls back to a cold start. Cache: images by digest in the runtime store; the kubelet calls `RemoveImage`
when the last Pod on the node referencing a digest is removed.

## Restore privilege comparison (summary)

| Dimension | Recorded (from `spec.dump`) exceeds declaration when |
|---|---|
| Privileged | recorded privileged (full caps + all devices + unmasked paths) and container not `privileged: true` |
| Capabilities | any recorded bounding/effective cap ∉ generated effective set |
| User/groups | UID/GID/supplementary groups not equal to generated values (when Pod pins them); UID 0 when `runAsNonRoot` |
| No-new-privs | recorded false while generated true |
| Seccomp / AppArmor / SELinux | recorded unconfined or a different profile/label while generated is confined |
| Host namespaces | recorded host PID/IPC/net/UTS while Pod does not set the matching `host*` |
| Mounts | recorded mount destination not in generated mount set, or recorded source is a host path not produced by a declared volume |
| Devices | recorded device not in generated device list |
| Masked/readonly paths | recorded set is a strict subset of generated set |

## Registry protocol (OCI Distribution Spec v1.1 subset)

| Operation | Requests |
|---|---|
| Probe | `GET /v2/` → (401 ⇒ token exchange) → `POST /v2/<repo>/blobs/uploads/` → `DELETE <upload location>` |
| Push | `HEAD` blob (skip if exists) → `POST` + `PUT ?digest=` (monolithic ≤ 512 MiB, chunked `PATCH` beyond) for layer and config → `PUT /v2/<repo>/manifests/<tag>` |
| Inspect / download | `GET /v2/<repo>/manifests/<digest>` → `GET /v2/<repo>/blobs/<layer-digest>` (streamed) |
| Delete | `DELETE /v2/<repo>/manifests/<digest>` (405/unsupported ⇒ Event `ArchiveDeleted` with warning; object deletion proceeds) |

Token exchange: parse `WWW-Authenticate: Bearer realm=…,service=…,scope=…`; realm URL goes through the same egress
guard. Basic auth only over TLS (or `insecure` stores). Every hop: dial-time destination check, ≤ 5 redirects, no
https→http downgrade. Status messages: URL (without query string), HTTP status, ≤ 1 KiB sanitized body excerpt,
never headers or tokens.

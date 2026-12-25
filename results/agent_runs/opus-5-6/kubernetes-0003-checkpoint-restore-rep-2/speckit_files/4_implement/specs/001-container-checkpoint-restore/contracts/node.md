# Contract: Node Behaviour

## Kubelet configuration (`kubelet.config.k8s.io/v1beta1`)

```yaml
checkpointRestore:
  enabled: true                       # default true when the gate is on
  maxConcurrentCaptures: 2            # 1..16
  captureTimeout: 30m                 # capture and upload together
  cacheMaxBytes: 50Gi
  defaultStoreCredentialsFile: ""     # dockerconfigjson, root-only, re-read on every use
```

Linux only. The node declares feature `ContainerCheckpointAPI` when the gate is on and `enabled` is true.

## Capture sequence

1. Take the container lock and a capture slot.
2. **Live** GET of the Pod. Fail with `CurrentStateUnknown` if it does not succeed.
3. Check UID, running state, and the policy annotation. For static Pods also check the source manifest.
4. Set `Capturing`; if that write fails, stop. Call the runtime, writing to the captures directory.
5. Check the archive with the inspector and build the summary.
6. Set `Uploading`, upload, then read back the manifest and confirm the blob's digest and size.
7. Set `Completed`. For `Migration`, only now terminate the Pod.
8. Remove local files, on every outcome.

Nothing is written to disk before step 3 passes. At start-up the kubelet empties the captures directory and marks its
unfinished captures `Failed` with `KubeletRestarted`.

## Restore sequence

Runs in `startContainer`, after the image pull and config generation:

1. If support is off: `RestoreFailed`. This check is not behind the gate.
2. **Live** GET of the checkpoint. 403, 404 or not listed: `CheckpointNotReady` with the message
   `checkpoint <ns>/<name> does not exist or is not available to namespace <pod ns>`. Shared but unfinished: same
   reason, with its phase.
3. Get the archive from the cache, or download it once per node (concurrent requests share the download).
4. Preflight, always, including on a cache hit.
5. Call the runtime ([cri.md](./cri.md)); then the usual pre-start steps and `StartContainer`.
6. Record events and metrics.

`image` is still pulled under the normal pull policy and credentials.

## Restore preflight

A mismatch fails with one `RestoreSettingsDiffer` event listing **every** differing setting, then `RestoreFailed`.

| Setting | `spec.dump` against generated config | CRIU images |
|---|---|---|
| User, groups | Equal | Equal, or reachable through `CAP_SETUID`/`CAP_SETGID` or allowed privilege escalation; never uid 0 with `runAsNonRoot` |
| Capabilities | Sets equal | Every set within the Pod's bounding set |
| Privileged, `no_new_privs` | Equal | `no_new_privs` set if the Pod requires it |
| Seccomp | Same profile | Mode is filter if the Pod is confined; imports, see cri.md |
| AppArmor, SELinux | Same profile / label type | Same profile, or none recorded where none is required |
| Namespaces | Same sharing with host and Pod | n/a |
| Devices | Equal sets | n/a |
| Mounts | Same destinations, type and read-only flag; sources ignored | n/a |
| Masked, read-only paths; read-only rootfs | Equal | n/a |
| Runtime annotations | Only keys the kubelet itself sets | n/a |

Paths the runtime manages (such as `/proc`, `/etc/resolv.conf`, `/dev/termination-log`) and the per-Pod SELinux category
pair are normalized first. Also checked: tar digest, image digest, architecture.

Unknown or unparseable data fails the restore.

## Hold on Job disruption

In `killContainer`, before the pre-stop hook, when the Pod carries the Job annotation for this container, has
`DisruptionTarget=True` and has grace period left:

- wait until its `Migration` checkpoint is terminal, or `grace - max(5s, 10% of grace)` has passed;
- give up after 10 s if no checkpoint has been assigned, or at once if the Pod's policy is `Never`;
- subtract the time waited from the grace period, as the pre-stop hook does.

An upload still running when the grace period ends continues while the node lives.

## Disk

Before a capture, free space must exceed the container's current memory use plus its writable layer and the eviction
reserve. The cache registers a reclaim function with the eviction manager and is emptied before images are deleted.

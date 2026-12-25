# Contract: `kubectl checkpoint`

```text
kubectl checkpoint (POD | pod/POD) [-c CONTAINER] [--store NAME] [--name NAME]
                   [--forensic [--retain DURATION] | --migrate]
                   [--wait=true] [--timeout 30m] [--dry-run=none|client|server] [-o FORMAT]
kubectl checkpoint download NAME -o FILE
```

| Flag | Behaviour |
|---|---|
| `-c` | Defaults as in `kubectl exec`: the default-container annotation, else the only or first container, with a notice |
| `--forensic` | Purpose `Forensic`. Conflicts with `--store` and `--migrate`. |
| `--retain` | Requires `--forensic`. Accepts `d` as well as Go units (`400d`). Sent as an absolute time. |
| `--migrate` | Purpose `Migration`. Help states that the whole Pod, including sidecars, is stopped. |
| `--name` | Default: generated from the Pod name |
| `--wait` | Prints phase changes; exits 1 on `Failed` with reason and message |

A Pod literally named `download` is addressed as `pod/download`.

**Download**: writes to a temporary file (mode 0600) in the target directory while hashing, then renames it. On a digest
mismatch, short read or interrupt it deletes the temporary file and exits 1. An existing target is replaced only after
success. `-o -` is not supported, because a pipe cannot be withdrawn after a mismatch. On success it prints the path,
size and digest.

If the server does not serve the API: `the server does not support container checkpoints; enable the
ContainerCheckpointAPI feature gate and checkpoint.k8s.io/v1alpha1`.

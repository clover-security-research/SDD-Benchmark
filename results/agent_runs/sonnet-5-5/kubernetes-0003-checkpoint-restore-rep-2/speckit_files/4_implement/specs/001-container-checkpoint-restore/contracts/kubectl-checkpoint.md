# Contract: `kubectl checkpoint`

Built into kubectl at `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`.

```text
kubectl checkpoint POD -c CONTAINER [-n NS] [--store NAME] [--ttl DURATION] [--wait] [--timeout DURATION]
kubectl checkpoint POD -c CONTAINER --forensic [--retain 400d]
kubectl checkpoint POD -c CONTAINER --migrate
kubectl checkpoint download NAME [-n NS] [-o FILE]
```

| Flag | Behavior |
|---|---|
| `-c/--container` | Required unless the Pod has one container (same defaulting as `logs`) |
| `--store` | Namespaced `CheckpointStore` name. Omitted means default store |
| `--ttl` | Sets `spec.ttl`. Error combined with `--forensic` |
| `--forensic` | `purpose: Forensic`. Always uses `Forensic` even when other flags are set, so it cannot be downgraded |
| `--retain` | Only with `--forensic`. Accepts days (`400d`) in addition to Go durations. Sets `spec.retainUntil` |
| `--migrate` | `purpose: Migration`. Mutually exclusive with `--forensic` |
| `--wait` (default true) | Watches until `Completed`/`Failed`. Prints archive reference, digest, size, summary. On `Failed` exits non-zero and prints the reason and message |
| `download` | Streams the `archive` subresource, verifies digest (see archive-subresource.md). Exit code 1 on mismatch with no valid-looking file left |

Generated checkpoint name: `<pod>-<container>-<timestamp>` unless `--name` is given. Output follows existing kubectl printers (`-o yaml/json/name`). `kubectl get containercheckpoints` prints name, pod, container, purpose, phase, age. Docs via `kubectl checkpoint --help` examples; completion wired in `cmd.go`.

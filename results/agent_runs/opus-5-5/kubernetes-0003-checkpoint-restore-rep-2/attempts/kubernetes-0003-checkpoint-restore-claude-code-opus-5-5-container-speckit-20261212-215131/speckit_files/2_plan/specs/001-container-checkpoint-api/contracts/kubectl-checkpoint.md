# Contract: `kubectl checkpoint`

Location: `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`. Registered in `cmd.go` under the "Troubleshooting and Debugging Commands" group, and hidden unless the server serves `checkpoint.k8s.io/v1alpha1` (discovery check). The name matches the spec. Using `kubectl alpha checkpoint` was considered and rejected because the server-side gate already marks it alpha, and the command errors clearly when the API is absent.

## Capture

```text
kubectl checkpoint POD [-c CONTAINER] [-n NS] [--name NAME] [--store [cluster/]NAME]
                   [--forensic [--retain DURATION]] [--migrate] [--ttl DURATION]
                   [--wait[=true]] [--timeout 10m] [-o name|yaml|json]
```

| Flag | Effect |
|---|---|
| `-c` | Container. Defaults to the `kubectl.kubernetes.io/default-container` annotation, then the only container; otherwise errors with the list. |
| `--name` | Object name. Default `<pod>-<container>-<yyyymmddhhmmss>`. |
| `--store` | `NAME` → `CheckpointStore`; `cluster/NAME` → `ClusterCheckpointStore`; unset → default store. |
| `--forensic` | `purpose: Forensic`. Mutually exclusive with `--migrate` and `--ttl`. |
| `--retain` | Requires `--forensic`. Accepts `d` units (`400d`). Sets `forensic.retainFor`. |
| `--migrate` | `purpose: Migration`. Prints a warning that the Pod will be terminated after upload. |
| `--ttl` | `ttlSecondsAfterCompletion`. |
| `--wait` | Default true. Waits for `Completed`/`Failed`. Exit 0 on Completed, 1 on Failed (prints `failureReason: failureMessage`). |

## Download

```text
kubectl checkpoint download NAME [-n NS] [-o FILE|-] [--no-verify]
```

- It streams `containercheckpoints/{name}/archive` to `FILE` (default `<name>.tar`) via `<FILE>.partial`, then renames.
- It verifies the sha256 against `status.archive.digest`. On a mismatch it deletes the partial file and exits 1 with `error: digest mismatch for checkpoint <ns>/<name>: expected sha256:<a>, got sha256:<b>; file removed` (FR-040).
- `--no-verify` skips the check and prints a warning.

## Errors (examples)

- API not served: `error: the server does not serve checkpoint.k8s.io/v1alpha1; the ContainerCheckpointAPI feature gate is disabled on the API server`
- Download forbidden: the server's message is passed through unchanged.

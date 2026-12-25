# Contract: `kubectl checkpoint`

Lives in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`. Uses only the generated client; no registry access.

## Create

```text
kubectl checkpoint POD -c CONTAINER [-n NS] [--name NAME] [--store STORE]
                   [--forensic [--retain DURATION]] [--migrate]
                   [--ttl DURATION] [--wait[=true]] [--timeout DURATION] [-o name|json|yaml]
```

| Flag | Effect |
|---|---|
| `-c` | Required when the Pod has more than one container. |
| `--name` | Checkpoint name; default `generateName: <pod>-<container>-`. |
| `--forensic` | `purpose: Forensic`. Incompatible with `--store`, `--migrate`, `--ttl`. |
| `--retain` | Only with `--forensic`. Duration with `d`/`h` units (`400d`); sent as an absolute `retainUntil`. |
| `--migrate` | `purpose: Migration`. Prints a warning that the Pod will be deleted after upload. |
| `--wait` | Default true: wait for `Completed` or `Failed`. |

Output on success: `containercheckpoint.checkpoint.k8s.io/<name> completed (sha256:…, 1.2GiB)`.
On `Failed`: exit 1, `error: checkpoint <name> failed: <reason>: <message>`.
On timeout: exit 1, the object is left in place and its name is printed.

## Download

```text
kubectl checkpoint download NAME -o FILE [-n NS]
```

1. Get the checkpoint; fail unless `Completed`.
2. `GET …/archive`, streaming to `FILE.partial` (mode 0600) while hashing.
3. Compare size and digest with `status.archive`. On match, rename to `FILE`. On mismatch, delete the partial file, exit 1:
   `error: digest mismatch for <name>: recorded sha256:aaa…, received sha256:bbb…; file discarded`.

`-o -` is rejected: an unverified archive is never written to stdout.

## Exit codes

`0` success; `1` any failure, with the server's message printed unchanged for `403`, `409`, `413`, `429`.

# Contract: `kubectl checkpoint`

Covers FR-037, FR-044. Implemented in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`.

## Create

```text
kubectl checkpoint POD -c CONTAINER [-n NAMESPACE]
    [--name NAME] [--store NAME] [--forensic [--retain DURATION]] [--migrate]
    [--ttl DURATION | --no-expire] [--wait[=true]] [--timeout DURATION] [-o name|json|yaml]
```

| Flag | Effect |
|---|---|
| `-c`, `--container` | Required unless the Pod has one container. |
| `--name` | Checkpoint name. Default: `generateName: <pod>-<container>-`. |
| `--store` | `storeRef` to a `CheckpointStore` in the namespace. Default: cluster default store. |
| `--forensic` | `purpose: Forensic`. Mutually exclusive with `--migrate`, `--store`, `--ttl`, `--no-expire`. |
| `--retain` | With `--forensic`: `retainUntil = now + DURATION`. Accepts Go durations plus a `d` suffix (`400d`). |
| `--migrate` | `purpose: Migration`. |
| `--ttl`, `--no-expire` | `expiration`. |
| `--wait` | Default true: wait for `Completed` or `Failed`, printing phase changes. |

| Exit | Meaning |
|---|---|
| 0 | `Completed` (or created, with `--wait=false`) |
| 1 | `Failed` — prints the failing condition's reason and message; API errors; timeout |

Output on success: `containercheckpoint.checkpoint.k8s.io/<name> completed (<size>, sha256:…)`.

## Download

```text
kubectl checkpoint download NAME -o FILE [-n NAMESPACE]
```

- Reads the checkpoint, requires phase `Completed`, then streams `…/archive` into `FILE.partial` (mode `0600`) while hashing.
- On a digest and size match with `status.archive`: renames to `FILE`, prints the digest.
- On mismatch, short read or interruption: removes `FILE.partial`, exits 1 with `digest mismatch: expected …, got …`. `FILE` is never created or replaced with unverified content.
- Refuses to overwrite an existing `FILE` without `--force`.
- `429`: retried with the server's `Retry-After`, up to `--timeout`.

`download` is a subcommand, so a Pod literally named `download` must be addressed as `kubectl checkpoint pod/download`.

## Display

`kubectl get` columns as in [api.md](./api.md). `kubectl describe containercheckpoint` shows source, store, purpose, expiry or retention, archive, summary, conditions and events; `kubectl describe pod` shows `Restore From` per container.

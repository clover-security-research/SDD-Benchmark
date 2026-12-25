# Contract: kubectl checkpoint

```text
kubectl checkpoint POD -c CONTAINER [-n NS] [--forensic] [--retain 400d] [--migrate]
                   [--store NAME] [--cluster-store NAME] [--ttl DURATION|0] [--wait] [--timeout 10m]
kubectl checkpoint download NAME [-n NS] [-o FILE]
```

- `--forensic` and `--migrate` are mutually exclusive; `--retain` requires `--forensic`; `d` suffix accepted.
- Prints the object name; with `--wait` blocks until `Completed`/`Failed` and prints the failure reason and message.
- `download` streams the `archive` subresource, hashes while writing, compares to `X-Checkpoint-Digest` and to `status.archive.digest`; on mismatch deletes the partial file, prints both digests, exits 1. Refuses non-`Completed`.
- Exit codes: 0 ok, 1 error/mismatch, 2 usage.

- Import has no dedicated flag. Register an external archive by applying a `ContainerCheckpoint` manifest with `spec.source.import` (see quickstart scenario 7).
- `X-Checkpoint-Digest` is treated as the digest of the streamed bytes and must equal `status.archive.digest`; the client's computed hash must match both.

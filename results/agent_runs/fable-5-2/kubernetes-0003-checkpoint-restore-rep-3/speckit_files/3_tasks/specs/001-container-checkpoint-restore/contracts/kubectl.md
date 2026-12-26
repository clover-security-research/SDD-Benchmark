# Contract: `kubectl checkpoint`

Package `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`. Standard flags (`-n`, `--context`, `-o`, …) apply.

## `kubectl checkpoint create POD -c CONTAINER`

| Flag | Meaning |
|---|---|
| `-c, --container` | Container name. Required unless the Pod has one container. |
| `--purpose` | `Diagnostic` (default), `Forensic`, `Migration`. |
| `--retention` | Duration (`400d`, `2160h`). Only with `--purpose=Forensic`. |
| `--store` | Namespace `CheckpointStore`. Not allowed with `Forensic`. |
| `--ttl` | Duration. Not allowed with `Forensic`. |
| `--name` | Object name. Default `<pod>-<container>-<5 random chars>`. |
| `--wait`, `--timeout` | Wait for a terminal phase. |
| `-o name\|json\|yaml` | Print the created object. |

Output without `-o`: `containercheckpoint.checkpoint.k8s.io/<name> created`. With `--wait`: exit 0 on `Completed`; exit 1 on `Failed`, printing the reason and message to stderr.

Days (`d`) are accepted in `--retention` and `--ttl` in addition to Go duration units.

## `kubectl checkpoint download NAME -f FILE`

| Flag | Meaning |
|---|---|
| `-f, --file` | Destination. Required. Refuses to overwrite unless `--force`. |

Behaviour:

1. GET the checkpoint; fail if it is not `Completed`.
2. Stream the `archive` subresource to `FILE.partial` (mode 0600), hashing as it writes.
3. If the digest equals `status.archive.digest`: rename to `FILE`, print `downloaded FILE (sha256:<hex>, <size>)`, exit 0.
4. Otherwise: remove `FILE.partial`, print `digest mismatch: expected <a>, got <b>` to stderr, exit 1. `FILE` is never created.

An interrupted transfer leaves no `FILE`.

## Other verbs

- `kubectl get containercheckpoints` columns: NAME, PURPOSE, PHASE, SOURCE, NODE, SIZE, AGE. Wide adds STORE, DIGEST, RETAIN-UNTIL.
- `kubectl get checkpointstores|clustercheckpointstores` columns: NAME, REGISTRY, REPOSITORY, READY, REASON, AGE (plus DEFAULT for cluster stores).
- `kubectl describe` for all three kinds, including conditions and events.
- Extending a forensic retention: `kubectl patch containercheckpoint NAME --subresource=retention --type=merge -p '{"spec":{"retentionSeconds":N}}'`; `retention` is added to the subresources `kubectl patch`/`get` accept.

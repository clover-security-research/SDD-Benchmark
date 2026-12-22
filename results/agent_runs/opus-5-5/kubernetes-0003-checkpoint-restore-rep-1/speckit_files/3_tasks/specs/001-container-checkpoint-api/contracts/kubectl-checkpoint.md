# Contract: `kubectl checkpoint`

Package: `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`. The command is registered only when
`KUBECTL_CONTAINER_CHECKPOINT=true` (`cmdutil.FeatureGate`) while the API is Alpha.

## Capture

```text
kubectl checkpoint POD [-c CONTAINER] [-n NS]
    [--forensic] [--retain DURATION]      # Forensic purpose; --retain implies nothing without --forensic → error
    [--migrate]                            # Migration purpose; mutually exclusive with --forensic
    [--store NAME | --cluster-store NAME]  # storeRef; --store is rejected with --forensic
    [--ttl DURATION]                       # non-forensic only
    [--name NAME]                          # default: <pod>-<container>-<unix time>
    [--wait] [--timeout DURATION]          # wait for Completed/Failed
    [-o name|yaml|json]
```

- `-c` defaults to the `kubectl.kubernetes.io/default-container` annotation or the only container, the same rules as
  `kubectl exec`.
- `DURATION` accepts Go durations plus a `d` suffix (`400d`). It is converted to `retentionSeconds` or
  `ttlSecondsAfterCompletion`.
- **Exit codes**:
  - `0`: created, or with `--wait`, Completed.
  - `1`: a usage, API or authorization error, or with `--wait`, `Failed`. A failure prints
    `checkpoint <ns>/<name> failed: <reason>: <message>`.

## Download

```text
kubectl checkpoint download NAME -o FILE [-n NS]
```

1. GET `containercheckpoints/NAME`. If it is not `Completed`, exit 1 with
   `checkpoint <ns>/<name> is <phase>; wait for Completed`.
2. GET `containercheckpoints/NAME/archive` and stream to `FILE.partial` (mode 0600), hashing with sha256.
3. On EOF, compare the hash with `status.archive.digest`.
   - **Equal**: fsync, rename to `FILE`, print `wrote FILE (<size>, <digest>)`.
   - **Different**: remove `FILE.partial`, then exit 1 with
     `digest mismatch: expected <status digest>, got <computed digest>`.
4. On any error, `FILE.partial` is removed and `FILE` is never created or overwritten. If `FILE` already exists and
   `--overwrite` is not set, exit 1 before downloading.

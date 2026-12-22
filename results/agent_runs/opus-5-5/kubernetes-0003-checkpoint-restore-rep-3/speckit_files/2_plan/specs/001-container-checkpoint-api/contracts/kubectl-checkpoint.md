# Contract: `kubectl checkpoint`

Location: `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`. Uses only client-go/dynamic or typed clients from staging.

## Capture

```
kubectl checkpoint POD -c CONTAINER [-n NS] [--name NAME] [--store NAME | --cluster-store]
                       [--forensic [--retain DURATION]] [--migrate]
                       [--ttl DURATION] [--wait[=true]] [--timeout 10m] [-o name|yaml|json]
```

| Flag | Effect |
|---|---|
| `-c` | required if Pod has >1 container (same rule as `kubectl exec`) |
| `--name` | default `<pod>-<container>-<yyyymmddhhmmss>` (truncated, valid DNS subdomain) |
| `--store` | `spec.storeRef: {kind: CheckpointStore, name}`; conflicts with `--forensic` |
| `--forensic` | `purpose: Forensic` |
| `--retain` | requires `--forensic`; accepts `400d`, `72h`, Go durations; sets `spec.retainUntil` = now + duration (client clock; server re-anchors to capture time) |
| `--migrate` | `purpose: Migration`; conflicts with `--forensic` |
| `--ttl` | `spec.ttlSecondsAfterCompletion`; conflicts with `--forensic` |
| `--wait` | default true: watch until `Completed`/`Failed`, print phase transitions to stderr |

Exit codes: 0 Completed (or created when `--wait=false`); 1 Failed/timeout/API error.

Output on failure (example):

```
error: checkpoint team-a/api-1-api-20261213100004 failed: PolicyNever: Pod team-a/api-1 is annotated checkpoint.k8s.io/policy=Never; checkpoints of this Pod are not allowed
```

API not served:

```
error: the server does not serve checkpoint.k8s.io/v1alpha1; enable feature gate ContainerCheckpointAPI and runtime-config checkpoint.k8s.io/v1alpha1=true on the API server
```

## Download

```
kubectl checkpoint download NAME -o FILE [-n NS]
```

- Fails early unless `status.phase=Completed` (message names phase and suggests `kubectl get containercheckpoint NAME -w`).
- Streams `GET …/archive` into `FILE.partial` while hashing; on success compares to `status.archive.digest` (and `X-Checkpoint-Digest`), renames to `FILE`, prints `wrote FILE (3.0 GiB, sha256:…)`.
- On mismatch: deletes partial file, exits 1: `error: digest mismatch for team-a/NAME: expected sha256:<a>, downloaded sha256:<b>; partial file removed`.
- `-o -` writes to stdout and verifies at end (non-zero exit on mismatch; cannot remove output).
- 403 on forensic archives returns the server message verbatim.
- Refuses to overwrite an existing `FILE` unless `--overwrite`.

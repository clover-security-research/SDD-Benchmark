# Contract: `kubectl alpha checkpoint`

Placement under `alpha` for the Alpha release: [research R18](../research.md#r18-kubectl-command-placement).
Code: `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`, registered in `staging/src/k8s.io/kubectl/pkg/cmd/alpha.go`.

## Capture

```text
kubectl alpha checkpoint POD [-c CONTAINER] [-n NS]
    [--name NAME]                 # default: generateName "<pod>-<container>-"
    [--forensic [--retain DURATION]]   # DURATION: Go duration or Nd (e.g. 400d)
    [--migrate]
    [--store NAME]                # CheckpointStore in NS; not allowed with --forensic
    [--ttl DURATION]              # not allowed with --forensic
    [--grant-restore NS[,NS…]]    # not allowed with --forensic
    [--wait[=true]] [--timeout 30m]
    [-o name|yaml|json]
```

- `-c` defaults to the `kubectl.kubernetes.io/default-container` annotation, then the only container; otherwise
  error listing container names (same as `kubectl exec`).
- `--forensic` and `--migrate` are mutually exclusive.
- With `--wait`, prints phase transitions and exits non-zero on `Failed` with the condition reason and message.

## Import

```text
kubectl alpha checkpoint import NAME --reference REF [--store NAME] [-n NS] [--wait]
```

## Download

```text
kubectl alpha checkpoint download NAME -o FILE [-n NS] [--forensic]
```

- GETs `/archive` (or `/forensicarchive` with `--forensic`; auto-selected from `spec.purpose` when the user can
  read the object).
- Writes to `FILE.partial`, hashes while writing, renames to `FILE` only if the SHA-256 equals
  `status.archive.digest`. On mismatch: deletes the partial file, exit code 1,
  `error: digest mismatch for checkpoint "team-a/web-1-app-x": expected sha256:…, got sha256:…; the archive in store "…" may be corrupt — re-run the download or check the store`.
- `-o -` streams to stdout and verifies at the end (non-zero exit on mismatch).

## Errors (examples)

- `error: checkpoints.checkpoint.k8s.io API is not enabled on this cluster; enable the ContainerCheckpointAPI feature gate on kube-apiserver, kube-controller-manager and kubelet`
- `error: cannot download forensic checkpoint "payments/evidence-1" with your permissions; forensic archives require get on containercheckpoints/forensicarchive (checkpoint-responder)`

# Contract: `kubectl checkpoint`

Alpha; available when the server serves `checkpoint.k8s.io/v1alpha1`.

```
kubectl checkpoint POD [-c CONTAINER] [--store NAME | --cluster-store NAME] [--ttl DURATION] [--wait] [-n NS]
kubectl checkpoint POD --forensic [--retain 400d] [-c CONTAINER] [-n NS]
kubectl checkpoint POD --migrate [-c CONTAINER] [-n NS]
kubectl checkpoint download NAME [-o FILE] [-n NS]
```

- Creates a `ContainerCheckpoint` named `<pod>-<container>-<suffix>`; prints the name; `--wait` (default for `--forensic`) watches until Completed/Failed and exits non-zero on Failed with the condition message.
- `--forensic` and `--migrate` are mutually exclusive. `--retain` accepts Go durations plus `d` suffix; valid only with `--forensic`.
- `download` streams `/archive` to a temp file in the target directory, computes sha256 on the fly, compares with `Docker-Content-Digest` and `status.archive.digest`, renames to `-o` (default `<name>.tar`) only on success. Mismatch or interrupted stream: delete temp file, exit non-zero, message names expected/actual digest (FR-030, US7).
- Lives in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`, registered in `pkg/cmd/cmd.go` under the alpha/other command group as the existing commands do.

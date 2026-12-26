# Contract: `kubectl checkpoint`

Implemented in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint`. Help text marks it as alpha.

```text
kubectl checkpoint POD [-c CONTAINER] [--name NAME] [--store STORE]
                   [--forensic [--retain DURATION] | --migrate]
                   [--ttl DURATION] [--allow-namespace NS]...
                   [--wait=true] [--timeout DURATION] [-o name|yaml|json]
kubectl checkpoint download NAME [-o FILE]
```

## Capture

- `-c` defaults like `kubectl exec`: the default-container annotation, else the only container; otherwise an error listing the names.
- `--retain` needs `--forensic` and accepts days (`400d`). `--ttl` and `--store` conflict with `--forensic`. `--forensic` and `--migrate` are exclusive.
- `--wait` prints phase changes to stderr. On `Failed` it prints reason and message and exits 1. Interrupting it does not cancel the capture.
- A Pod named `download` is addressed as `pod/download`.

## Download

- Default file: `<name>.tar`. An existing file is not overwritten without `--force`. `-o -` writes to stdout and reports verification through the exit code.
- Data goes to `<file>.partial` with mode 0600, is checked against `status.archive.digest` and the size, then renamed. On any failure the partial file is removed and the exit code is 1.
- Prints a one-line reminder that the archive contains process memory.

`kubectl get` columns: `NAME, POD, CONTAINER, PURPOSE, PHASE, SIZE, AGE` (wide: `NODE, STORE, EXPIRES, REASON`) and, for stores, `NAME, ENDPOINT, REPOSITORY, READY, REASON, AGE` (cluster: `DEFAULT`).

# Contract: `Container.restoreFrom` (core/v1)

## Shape

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: {name: match, namespace: match-prod}
spec:
  template:
    spec:
      containers:
      - name: server
        image: ghcr.io/talon/match@sha256:aa…   # still required; must match the checkpoint's recorded image
        restoreFrom:
          checkpoint:
            name: warm-match-server
            namespace: match-staging            # optional; default = Pod namespace
```

Gate off: field dropped on create/update of objects not already using it; ignored by kubelet.

## API server behaviour on Pod CREATE

| Case | Result |
|---|---|
| `restoreFrom` on initContainer / ephemeralContainer | 422 `spec.initContainers[i].restoreFrom: Forbidden: restoreFrom is supported only on regular containers` |
| same-namespace reference | admitted (checkpoint may not exist yet) |
| cross-namespace, grant exists (data-model §4 predicate) | admitted |
| cross-namespace, no grant | 403 `pods "<name>" is forbidden: container "<c>" restores checkpoint <srcNS>/<name>, but namespace <srcNS> has no CheckpointRestoreGrant allowing namespace <podNS>; ask an admin of <srcNS> to create one` (surfaces as `FailedCreate` on owning controllers) |
| admission config `rejectImportedRestore: true` and checkpoint is imported | 403 naming the setting |

## Kubelet behaviour per (re)start

| Situation | Container state | Event |
|---|---|---|
| node `checkpointRestore.enabled=false` or gate off on node | waiting `RestoreFailed`: "checkpoint restore is disabled on node <n>" | `RestoreFailed` |
| GET checkpoint forbidden (grant revoked / missing) | waiting `RestoreFailed`: names checkpoint and missing grant | `RestoreFailed` |
| checkpoint not found | waiting `RestoreFailed`: `CheckpointNotFound` | `RestoreFailed` |
| checkpoint not `Completed` | waiting `CheckpointNotReady` (Pod stays `ContainerCreating`; retried) | — |
| imported and `allowImportedRestore=false` | waiting `RestoreFailed`: "restore from imported checkpoints is disabled on this cluster" | `RestoreFailed` |
| archive digest mismatch | waiting `RestoreFailed`: `DigestMismatch: expected <a> got <b>`; cache entry discarded | `RestoreFailed` |
| image mismatch | waiting `RestoreFailed`: "container image <x> does not match checkpoint image <y>" | `RestoreFailed` |
| recorded settings exceed Pod | waiting `RestoreFailed`: "checkpoint requires settings the Pod does not grant: capabilities [SYS_ADMIN]; privileged=true; hostPath mount /var/run" | `RestoreFailed` |
| runtime lacks restore support / CRIU error | waiting `RestoreFailed` with runtime message | `RestoreFailed` |
| success | running | `Restored` (+ `RestoreSettingsDiffer` listing differences if any) |

Never falls back to the image entrypoint. Env, volumes, SA token come from the Pod spec. `RestoreFailed` uses CrashLoop-style backoff.

## Node fetch/caching

- One fetch per (node, digest); concurrent starts share it (singleflight).
- Before reusing a cached archive for a Pod, kubelet performs an authorized GET of the checkpoint for that Pod (node authorizer graph edge Pod→checkpoint + grant evaluation).

# Contract: `kubectl checkpoint`

Package: `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`. Always available as `kubectl alpha checkpoint …`; also
registered as top-level `kubectl checkpoint …` when `KUBECTL_CONTAINER_CHECKPOINT=true`. Examples below use the
top-level form. The command only talks to the API server; it never needs node or registry access.

## `kubectl checkpoint POD [-c CONTAINER] [flags]`

Creates a `ContainerCheckpoint` with `spec.source.pod` = `{name, uid, containerName}` (UID read from the live Pod so a
recreated Pod with the same name is not captured by mistake).

| Flag | Default | Effect |
|---|---|---|
| `-c, --container` | default container (`kubectl.kubernetes.io/default-container` or the only one) | Container name. |
| `-n, --namespace` | current | Namespace of the Pod and of the checkpoint. |
| `--name` | `<pod>-<container>-<unix-seconds>` (truncated to 253) | Object name. |
| `--store` | none (default store) | `CheckpointStore` name, or `cluster/<name>` for a `ClusterCheckpointStore`. |
| `--forensic` | false | `purpose: Forensic`. Mutually exclusive with `--migrate`, `--store`, `--ttl`. |
| `--retain` | none (controller default 90 d) | Only with `--forensic`; Go duration plus `d` suffix (`400d`). Sets `spec.retainUntil = now + retain`. |
| `--migrate` | false | `purpose: Migration`. |
| `--ttl` | none (controller default) | Sets `ttlSecondsAfterCompletion`. |
| `--wait` | true | Watch until `Completed`/`Failed`; prints phase transitions. |
| `--timeout` | `30m` | For `--wait`. |
| `-o, --output` | name | Standard printer flags. |

Exit codes: `0` Completed (or created with `--wait=false`); `1` Failed — prints `error: checkpoint <ns>/<name> failed:
<reason>: <message>`; `1` on API errors (admission messages printed verbatim).

## `kubectl checkpoint download NAME -o FILE`

1. GET the checkpoint; if not `Completed`, fail with phase and reason.
2. GET `…/archive`, write to `FILE.partial`, SHA-256 while streaming.
3. Compare with `status.archive.digest`:
   - match ⇒ rename to `FILE`, print `<FILE>: <bytes> bytes, digest <digest> verified`.
   - mismatch ⇒ remove `FILE.partial`, exit 1:
     `error: digest mismatch for <ns>/<name>: expected <d1>, got <d2>; the partial file was removed`.
4. `-o -` streams to stdout and verifies at the end (non-zero exit on mismatch; caller is responsible for the bytes).

Refuses to overwrite an existing `FILE` unless `--overwrite`.

## `kubectl checkpoint import NAME --reference REF [--store NAME]`

Creates a `ContainerCheckpoint` with `spec.source.import.reference`. `--wait` as above.

## `kubectl describe containercheckpoint` / `get`

Printer columns per [checkpoint-v1alpha1-types.md](./checkpoint-v1alpha1-types.md). `describe` shows archive,
summary, retention deadline, hold and conditions; it never shows store credentials.

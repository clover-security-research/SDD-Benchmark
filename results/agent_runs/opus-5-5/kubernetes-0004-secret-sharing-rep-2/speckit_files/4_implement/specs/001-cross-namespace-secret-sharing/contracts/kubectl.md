# Contract: kubectl (FR-038)

## `kubectl create secretexport NAME`

| Flag | Maps to | Notes |
|---|---|---|
| `--secret` (required) | `spec.secretName` | |
| `--keys=a,b` | `spec.keys` | |
| `--consumer-namespace=ns` (repeatable) | `spec.consumers.namespaces` | |
| `--consumer-selector='k=v,...'` | `spec.consumers.namespaceSelector` | `--consumer-selector=''` → `{}` (all) |
| `--remote-consumer=cluster/ns` (repeatable) | `spec.consumers.remote` | |
| `--distribution=Pull\|Push` | `spec.distribution` | |
| `--push-target-name`, `--push-as=Secret\|ConfigMap` | `spec.push` | only with Push |
| `--allow-representation=ConfigMap` | `spec.allowedRepresentations` | `Secret` always included |

Plus standard create flags (`--dry-run`, `-o`, `--save-config`, `--field-manager`, `--validate`).

## `kubectl create secretimport NAME`

| Flag | Maps to |
|---|---|
| `--from=ns/export` (required) | `spec.exportRef` |
| `--peer=clusterID` | `spec.peer` |
| `--target-name` | `spec.targetName` |
| `--as=Secret\|ConfigMap` | `spec.representation` |
| `--map=from=to` (repeatable) | `spec.keyMappings` |

## `kubectl describe secretimport|secretexport`

Shows spec (key names, never values), conditions with reason/message, `lastSyncTime`, `sourceResourceVersion`, the remote attempt block (HTTP code, error category) and, for exports, the consumers table (`NAMESPACE  LISTED  MODE  LAST SYNC  PROBLEM`). Events are appended as for other describers. Works for a `view`-only user (no Secret reads).

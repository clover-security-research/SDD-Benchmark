# Contract: events, metrics, kubectl output

Nothing here may contain a Secret value or anything derived from one (FR-041). Condition reasons are listed in [../data-model.md](../data-model.md).

## Events

Recorded on the `SecretImport`, on state transitions only. Component: `secret-sharing-controller`.

| Type | Reason | When |
|------|--------|------|
| Normal | `Synced` | Became synced, or delivered a new source version |
| Normal | `Adopted` | Took over an existing object; message names it |
| Warning | `ExportMissing` | |
| Warning | `NotAConsumer` | |
| Warning | `RemoteUnavailable` | Message: failure class and status code |
| Warning | `Conflict` | Message names the existing object and, if managed, its manager |
| Warning | other `Synced=False` reasons | Same reason string as the condition |

Push conflicts and adoptions are recorded as events on the `SecretExport`.

## Metrics (kube-controller-manager, stability ALPHA)

| Name | Type | Labels |
|------|------|--------|
| `secret_sharing_sync_total` | counter | `kind` (`import`, `push`), `result` (condition reason) |
| `secret_sharing_sync_duration_seconds` | histogram | `kind` |
| `secret_sharing_remote_fetch_total` | counter | `peer` (registered names only), `result` (`success` or failure class) |
| `secret_sharing_export_consumers` | gauge | `namespace` (exporting namespace) |

## Audit

Writes to copies are made by `system:serviceaccount:kube-system:secret-sharing-controller`. The copy's annotations name the export; its owner reference (import) or `sharing.k8s.io/push` annotation names what caused it (FR-042).

## kubectl

```text
kubectl create secretexport NAME --secret=NAME
    [--key=K ...] [--consumer-namespace=NS ...] [--consumer-selector=SELECTOR]
    [--remote-consumer=CLUSTER/NS ...] [--allow-configmap]
    [--push [--push-target-name=NAME] [--push-as-configmap] [--push-adopt-existing]]

kubectl create secretimport NAME --export=NAMESPACE/NAME
    [--cluster=PEER] [--target-name=NAME (default: NAME)] [--as-configmap]
    [--map-key=FROM=TO ...] [--adopt-existing]
```

`kubectl get secretimports` columns: `NAME`, `EXPORT`, `TARGET`, `SYNCED`, `REASON`, `LAST SYNC`, `AGE`.

`kubectl get secretexports` columns: `NAME`, `SECRET`, `DISTRIBUTION`, `CONSUMERS`, `READY`, `AGE`.

`kubectl describe secretimport` shows: export reference, source cluster, target kind and name, key mapping, adopt flag, `Synced` status, reason, message, last sync time, source version, events.

`kubectl describe secretexport` shows: source Secret name, keys, consumers, remote consumers, distribution and push settings, allowed representations, `Ready`, and a consumer table (`CLUSTER`, `NAMESPACE`, `LISTED`, `LAST SYNC`, `CONFLICT`) with a note when truncated.

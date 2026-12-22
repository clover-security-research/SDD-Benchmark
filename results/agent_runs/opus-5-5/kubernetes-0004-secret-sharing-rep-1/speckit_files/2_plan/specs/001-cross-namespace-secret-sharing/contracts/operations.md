# Contract: Configuration, kubectl, metrics and events

## Feature gate (FR-031)

| Gate | Components | Since | Default | Stage |
|---|---|---|---|---|
| `CrossNamespaceSecretSharing` | kube-apiserver, kube-controller-manager | 1.39 | false | Alpha |

Controller name `secret-sharing-controller`; disable individually with `--controllers=*,-secret-sharing-controller`.

## Flags / component config (FR-032)

| Component | Flag | Config field (`KubeControllerManagerConfiguration.SecretSharingController`) | Default |
|---|---|---|---|
| kube-controller-manager | `--concurrent-secret-sharing-syncs` | `ConcurrentSecretSharingSyncs` | 10 |
| kube-controller-manager | `--secret-sharing-excluded-namespaces` | `ExcludedNamespaces` | `kube-system,kube-public,kube-node-lease` |
| kube-controller-manager | `--secret-sharing-remote-sync-period` | `RemoteSyncPeriod` | `60s` (min 10s) |
| kube-apiserver | `--secret-sharing-excluded-namespaces` | — | `kube-system,kube-public,kube-node-lease` |

Operators must set the excluded set identically on both components; a mismatch only affects create-time warnings (controller behaviour is authoritative).

## kubectl (FR-034)

```text
kubectl create secretexport NAME --secret=SECRET [--key=K]... [--consumer-namespace=NS]... [--consumer-selector=SEL]
        [--push [--target-name=N] [--representation=Secret|ConfigMap]] [--allow-configmap] [--dry-run=...] [-o ...]
kubectl create secretimport NAME --export=NS/NAME [--cluster=ID] [--target-name=N] [--representation=Secret|ConfigMap]
        [--map-key=FROM=TO]... [--adopt-existing] [--dry-run=...] [-o ...]
```

`kubectl describe secretimport` prints: Export (`[cluster/]ns/name`), Bound Export UID, Target, Representation, Key Mapping, Synced (status/reason/message), Last Sync Time, Source Resource Version, Events.
`kubectl describe secretexport` prints: Secret, Keys, Distribution, Push Target, Allow ConfigMap, Consumers (namespaces, selector, remote), and a status table `CLUSTER NAMESPACE MODE LISTED LAST SYNC CONFLICT`, Events.
Neither describer reads Secrets or ConfigMaps.

## Metrics (FR-033) — subsystem `secret_sharing_controller`, stability ALPHA

| Name | Type | Labels |
|---|---|---|
| `sync_total` | Counter | `kind` (`import`,`push`), `result` (condition reason) |
| `sync_duration_seconds` | Histogram | `kind` |
| `remote_fetch_total` | Counter | `peer_cluster`, `code` |
| `consumers` | Gauge | `exporting_namespace` |

## Events (FR-033)

| Object | Type | Reason | Message (names/key names only) |
|---|---|---|---|
| SecretImport | Normal | `Synced` | `synced <Kind> "<target>" from <export> at resourceVersion <rv>` |
| SecretImport | Warning | `ExportMissing` | `SecretExport <ref> not found (or recreated with a new UID; recreate this import to re-bind)` |
| SecretImport | Warning | `NotAConsumer` | `namespace "<ns>" is not a listed consumer of <ref>; local copy kept but no longer updated` |
| SecretImport | Warning | `RemoteUnavailable` | per [peer-fetch.md](./peer-fetch.md) |
| SecretImport / SecretExport | Warning | `TargetConflict` | `<Kind> "<ns>/<target>" exists and is not owned by this <import/export>; set spec.adoptExisting (import) or annotate it with sharing.k8s.io/adopt-from=<ns>/<export> (push)` |
| SecretImport / SecretExport | Normal | `Adopted` | `adopted existing <Kind> "<ns>/<target>" in place` |

Events are emitted on transitions, not on every no-op resync.

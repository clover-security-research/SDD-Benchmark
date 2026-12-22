# Contract: Metrics, Events, Audit

## Metrics (stability ALPHA, `k8s.io/component-base/metrics`)

| Name | Type | Labels | Emitted by |
|---|---|---|---|
| `checkpoint_captures_total` | Counter | `purpose` (Diagnostic/Migration/Forensic), `result` (success/failure reason) | kubelet; controller for failures before assignment |
| `checkpoint_capture_duration_seconds` | Histogram (0.5 s … 1800 s) | `purpose` | kubelet (Capturing → Completed) |
| `checkpoint_archive_bytes` | Histogram (1 MiB … 64 GiB, ×4) | `origin` | kubelet, controller (imports) |
| `checkpoint_restores_total` | Counter | `result` (success, `CheckpointNotReady`, `RestoreNotPermitted`, `RestoreSettingsExceedPod`, `RestoreFailed`) | kubelet |
| `checkpoint_restore_duration_seconds` | Histogram (0.1 s … 600 s) | `cached` (true/false) | kubelet |
| `checkpoint_store_probe_total` | Counter | `result` (Ready reason) | kube-controller-manager |

No label contains namespace, name, URL or user input (cardinality + secrecy). Names are exactly those in FR-039;
`hack/verify-instrumentation.sh` stable-metric lists are not touched (ALPHA).

## Events

| Object | Reason | Type | Message example |
|---|---|---|---|
| ContainerCheckpoint | `Captured` | Normal | `captured container "app" of pod "web-1" on node "n1" (4.0 GiB)` |
| ContainerCheckpoint | `Uploaded` | Normal | `uploaded to reg.example/team-a@sha256:…` |
| ContainerCheckpoint | `Imported` | Normal | |
| ContainerCheckpoint | `CaptureFailed` | Warning | reason + specific message |
| ContainerCheckpoint | `ArchiveDeleted` | Normal | |
| Pod | `Restored` | Normal | `container "app" restored from checkpoint "team-a/warm-1" (sha256:…) in 14.2s` |
| Pod | `RestoreFailed` | Warning | |
| Pod | `RestoreSettingsDiffer` | Normal | `archive runs as uid 1000 (pod declares runAsUser unset); capabilities: archive [] ⊂ pod [NET_BIND_SERVICE]` |
| Pod | `RestoreSettingsExceedPod` | Warning | `archive exceeds pod settings: privileged=true (pod: false); capabilities SYS_ADMIN not declared; mount /host not declared as a volume` |

## Audit

Distinct subresources (`archive`, `forensicarchive`, `retention`) let audit policy target archive reads and hold
changes. `cluster/gce/gci/configure-helper.sh` default audit policy and the kind/local-up audit examples log
`containercheckpoints/archive` and `/forensicarchive` at `Metadata` level and all `containercheckpoints`,
`checkpointstores`, `clustercheckpointstores` writes at `RequestResponse` minus Secret data (none is embedded).

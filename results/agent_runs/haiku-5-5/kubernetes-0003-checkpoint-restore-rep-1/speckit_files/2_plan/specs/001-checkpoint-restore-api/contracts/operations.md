# Contract: RBAC, events, metrics, audit, and configuration

**Feature**: `001-checkpoint-restore-api` | **Spec**: FR-037 to FR-046 in [../spec.md](../spec.md)

## RBAC

| Role | Binding | Rules |
|------|---------|-------|
| `view` (aggregated) | Namespace, via `rbac.authorization.k8s.io/aggregate-to-view: "true"` | `get`, `list`, `watch` on `containercheckpoints`, `checkpointstores`; `get` on `containercheckpoints/archive` (FR-037). |
| `edit` (aggregated) | Namespace, via `aggregate-to-edit` | `view` rules, plus `create`, `update`, `patch`, `delete` on `containercheckpoints`. `get` on archive. No store writes (FR-038). |
| `admin` (aggregated) | Namespace, via `aggregate-to-admin` | `edit` rules, plus full write on `checkpointstores` (FR-039). |
| `checkpoint-security-responder` | ClusterRole, not bound by default. Operators bind it. | `create`, `get`, `list`, `watch`, `update` on `containercheckpoints` in all namespaces; `get` on `containercheckpoints/archive` in all namespaces; `get`, `list`, `watch` on `pods` in all namespaces (FR-040). No `nodes`, `nodes/proxy`, `nodes/checkpoint`, or `pods/exec`. |
| `clustercheckpointstores` management | ClusterRole `system:checkpoint-store-admin`, bound to operators only | Full write on `clustercheckpointstores`. Not in `admin`. |

Acceptance checks (SC-009 review, automated):
- A test enumerates every new ClusterRole and asserts that no rule grants node resources, `nodes/*`, DaemonSet writes, or `*` verbs. Lives in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`.
- The aggregation tests assert the view, edit, and admin sets above.

## Events

| Object | Reason | When |
|--------|--------|------|
| `ContainerCheckpoint` | `CaptureStarted` | Kubelet calls `CheckpointPod`. |
| `ContainerCheckpoint` | `CaptureCompleted` | Capture succeeded locally. |
| `ContainerCheckpoint` | `UploadStarted` / `UploadCompleted` | Store push. |
| `ContainerCheckpoint` | `ImportCompleted` / `ImportFailed` | Lifecycle controller import. |
| `ContainerCheckpoint` | `CaptureFailed` | Any capture failure, with reason. |
| `ContainerCheckpoint` | `ArchiveDeleted` / `ArchiveDeleteFailed` | Deletion path. |
| Restoring Pod | `Restored` | `StartContainer` succeeded for restored containers. |
| Restoring Pod | `RestoreFailed` | Any restore failure. |
| Restoring Pod | `RestoreSettingsDiffer` | Security context of restoring container differs from archive (FR-031). |
| `CheckpointStore` | `ProbeSucceeded` / `ProbeFailed` | Only on transition, not every probe (avoids event spam). |

Event messages follow the same actionable rule as validation (URL, status, reason).

## Metrics

Names are in the owning subsystem (`kubelet_` and `kube_controller_manager_`) and follow the existing naming style.

| Metric | Type | Labels | Owner |
|--------|------|--------|-------|
| `kubelet_checkpoint_capture_total` | counter | `purpose`, `result` (`success`, `policy_never`, `runtime_unsupported`, `error`) | kubelet |
| `kubelet_checkpoint_capture_duration_seconds` | histogram | `purpose`, `result` | kubelet |
| `kubelet_checkpoint_restore_total` | counter | `result` (`success`, `checkpoint_not_ready`, `restore_failed`) | kubelet |
| `kubelet_checkpoint_restore_duration_seconds` | histogram | `result` | kubelet |
| `kubelet_checkpoint_cache_fetch_total` | counter | `result` (`hit`, `fetched`, `digest_mismatch`) | kubelet |
| `kube_controller_manager_checkpoint_store_probe_total` | counter | `kind`, `result` (`ready`, `auth_failed`, `unreachable`, `tls_error`, `not_writable`) | KCM |
| `kube_controller_manager_checkpoint_store_probe_duration_seconds` | histogram | `kind`, `result` | KCM |
| `kube_controller_manager_checkpoint_lifecycle_transitions_total` | counter | `from`, `to`, `reason` | KCM |

Cardinality guard: `result` and `reason` are fixed enums. Namespace and name are never labels.

## Audit

- Create, update, and delete of `containercheckpoints`, `checkpointstores`, and `clustercheckpointstores` are audited at `Metadata` level by the default policy. `RequestResponse` is not used, so archive bytes are not logged.
- Reads of `containercheckpoints/archive` are audited at `Metadata` level with the subresource name, to satisfy FR-046 without logging bytes.
- Add the new resources and the archive subresource to the GCI audit policy in `cluster/gce/gci/configure-helper.sh`, and cover them in `cluster/gce/gci/audit_policy_test.go`.

## Configuration

| Flag or setting | Component | Default | Constraint | FR |
|-----------------|-----------|---------|------------|----|
| `--feature-gates=ContainerCheckpointAPI=true` | apiserver, KCM, kubelet | `false` | Alpha. Kubelet also needs `ContainerCheckpoint` (on by default). | FR-042 |
| `--checkpoint-store-probe-interval` | KCM | `60s` | Min 10s | FR-015, FR-043 |
| `--checkpoint-store-probe-timeout` | KCM | `10s` | Fixed at 10s in alpha | FR-016 |
| `--checkpoint-default-removal-after` | KCM | `168h` (7 days) | Applies to non-forensic | FR-021, FR-043 |
| `--checkpoint-default-forensic-retention` | apiserver | `2160h` (90 days) | Applies to Forensic without explicit `retention` | FR-022, FR-043 |
| `--checkpoint-max-archive-size` | kubelet and KCM | `64Gi` | Checked before upload | FR-043, spec Assumptions |
| `--checkpoint-capture-timeout` | kubelet | CRI default | Passed as `CheckpointPod` deadline | Node-cri contract |
| `--checkpoint-restore-timeout` | kubelet | `5m` | Passed as `RestorePod` deadline | Node-cri contract |
| Default store | apiserver reads `ClusterCheckpointStore` with `spec.default=true` | none | Operator-created | FR-013 |

Configuration errors are reported at startup with the flag name and the accepted range, not a generic message.

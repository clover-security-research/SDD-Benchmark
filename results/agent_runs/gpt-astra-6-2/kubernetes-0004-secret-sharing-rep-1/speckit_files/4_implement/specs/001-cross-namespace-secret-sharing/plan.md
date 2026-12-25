# Implementation Plan: Cross-Namespace Secret Sharing

**Feature** `001-cross-namespace-secret-sharing` · **Checkout** detached at `d576041686e` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Serve namespaced SecretExport and SecretImport resources in the built-in API server. Authorize publication and establish local bindings on API writes. A controller in kube-controller-manager reconciles ordinary Secrets and ConfigMaps. Existing workloads continue to use their local object names during migration and rotation.

## Technical Context

| Area | Design |
|---|---|
| Language and dependencies | Go 1.27.0 per go.mod, apimachinery, generic apiserver registry, client-go informers and workqueues, component-base metrics, Go HTTP/TLS. Use checkout dependencies. |
| Platform and storage | Kubernetes control plane, existing etcd-backed REST storage, namespaced core/v1 targets. Data remains subject to the cluster's configured encryption and audit policies. |
| Alpha lifecycle | Register CrossNamespaceSecretSharing at v1.39, default false. Require the gate for serving and reconcile only when discovery confirms the API is served. With gate enabled, enable the version by default, respecting explicit runtime-config disablement. Register the controller by default subject to controller selection. |
| Scale and timing | About 4,100 namespaces. Local rotation p99 ≤60 s, healthy remote rotation ≤120 s at 60 s polling, all pilot copies <120 s. Namespace events drive push discovery with a ten-minute repair scan. |
| Validation | Go unit tests, real apiserver/etcd integration, two-cluster and high-fanout acceptance runs. Measure target object availability from successful source write. |

## Constitution Check

Before research, the project constitution contains only template placeholders. The applicable repository gates are staged API ownership, generated file integrity, dependency workflow, Go license headers, focused changes and relevant tests. After design, the API and client packages stay in staging with dependencies directed into staging from the main module. Plan to run `make update` for generated artifacts and verify a second run is clean. New Go files take the repository boilerplate. No module changes are anticipated. Both checks pass.

## Project Structure

| Repository path | Planned responsibility |
|---|---|
| staging/src/k8s.io/api/sharing/v1alpha1, staging/src/k8s.io/client-go | Wire types and generated typed clients, apply configurations, listers and informers |
| pkg/apis/sharing, pkg/registry/sharing | Internal hub, conversions/defaults, validation, install, stores, status and peer data endpoint |
| pkg/controlplane/instance.go, pkg/controlplane/import_known_versions.go, pkg/controlplane/apiserver/aggregator.go | Storage provider, scheme installation, discovery priority and conditional serving |
| pkg/features, cmd/kube-apiserver/app/options, cmd/kube-controller-manager/app/options | Gate registration and common sharing policy file wiring |
| pkg/controller/secretsharing, cmd/kube-controller-manager/app | Queues, scoped clients, controller descriptor and flags |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/kubectl | Default roles, discovery-driven create/apply and describe |
| test/integration/secretsharing, test/e2e/auth | Real admission, reconciliation, peer and migration coverage |

### Reconciliation and rollout

Index imports by export namespace/name and UID, exports by source Secret, and push records by export UID. Enqueue affected subscriptions on source, declaration, destination metadata or namespace changes. Use metadata watches and scoped GETs for sensitive payloads. Fan out to independent destination queue items, coalesce rotations, use bounded workers, jitter remote polls and retry conflicts with fresh reads. Refresh grants before push writes and peer fetches. Serialize reconciliation per target and rely on API version/UID preconditions across controller restarts and leader changes.

Commit the complete target before marking success. Use a controller-owned target annotation with binding identity and source version for retry recovery. Skip unchanged writes. Batch consumer status updates by export using optimistic concurrency, retain per-binding receipts and derive one entry per receiving cluster/namespace. Measure status size and write rate at pilot scale against actual storage/request limits. Preserve existing status on retryable failures. Emit Events on transitions and use dedicated controller credentials for audit attribution. Configure audit at Metadata level for data fetches and sensitive resource bodies.

Roll out trusted policy, API serving and controller before creating declarations. Quiesce the old writer, grant adoption for its existing UID, validate a canary rotation and broaden namespace selection. For rollback stop the controller, then disable API serving. Persisted declarations can resume on re-enable. Ordinary targets remain readable. Exercise explicit import deletion with the gate enabled so its finalizer can finish.

### Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [API and operator contract](contracts/sharing.md) · [Validation guide](quickstart.md)

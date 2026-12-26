# Implementation Plan: Cross-Namespace Secret Sharing

**Feature** `001-cross-namespace-secret-sharing` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Serve SecretExport and SecretImport in the API server and reconcile ordinary namespaced Secrets and ConfigMaps in kube-controller-manager. Authorize local pull at admission, push at delivery and remote pull at each fetch. Workloads continue to read the same object names throughout migration and rotation.

## Technical Context

| Area | Plan |
|---|---|
| Language and platform | Go 1.27 as pinned in go.mod. Native Kubernetes control plane and kubectl. |
| Dependencies and storage | Reuse apimachinery selectors and conditions, generic apiserver REST storage backed by etcd, client-go informers and workqueues, component-base metrics and Go HTTP/TLS. Store alpha objects at v1alpha1 and apply ordinary storage policy to targets. No storage migration. |
| Performance | Local update to readable target p99 ≤60 seconds. Healthy peer ≤120 seconds at 60-second polling. Reconcile new push namespaces on events and within the ten-minute sweep. |
| Capacity | Benchmark 4,100 destinations with real API writes, a concurrent reader and the actual etcd request limit. Budget at least 69 target writes/second for a one-minute fan-out plus status, reads and retries. Measure queue delay, throttling and serialized consumer status size with long names before fixing worker and client budgets. |
| Tests | Table-driven validation, fake clock and transport, registry strategy tests, real apiserver/etcd integration, kubectl tests, two-cluster and pilot load runs. See [quickstart](quickstart.md). |

## Constitution Check

Pre-research check passed. The repository constitution is an unratified template with no active principles. Repository instructions require staged public APIs, license headers, generator-owned outputs and focused tests. Post-design check passed against those requirements. All proposed imports flow from in-tree components to staging or between staging modules. Use existing dependencies and run `make update` for generated code, clients, schemas and fixtures.

## Project Structure

| Path from repository root | Implementation responsibility |
|---|---|
| staging/src/k8s.io/api/sharing/v1alpha1 and pkg/apis/sharing | Public objects, internal types, installation, conversion, defaults and validation. Generate staged client-go clients, listers, informers and apply configurations. |
| pkg/registry/sharing and pkg/controlplane/instance.go | REST stores, status strategies, binding admission dependencies, peer data handlers and group installation. Register version priorities, discovery and storage encoding alongside existing built-in groups. |
| pkg/features and cmd/kube-apiserver/app | Register alpha gate, gate discovery/storage, configure trusted peers and eligibility labels. |
| pkg/controller/secretsharing and cmd/kube-controller-manager/{app,names} | Controller descriptor, dedicated identity, workers, metrics, queues, event recording and peer transport. Add settings through pkg/controller/apis/config and its versioned configuration. |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Aggregate edit/view rules and least-privilege controller role. Bind incoming peer identities separately. |
| staging/src/k8s.io/kubectl/pkg/{cmd/create,describe} | Register create commands and GroupKind describer. Support dry-run and printers. |
| test/integration and test/e2e | Verify real admission, RBAC, watches, controller restart, storage and pull-secret handover. |

### Delivery sequence

1. Install the gated API, storage, identity checks and RBAC together. With the gate off, omit serving and skip controller startup. Gate on starts the controller by default when the alpha version is served. Support independent disablement with `--controllers=*,-secret-sharing-controller`. Gate rollback leaves targets intact and re-enabling resumes reconciliation.
2. Deliver local pull first. Index exports by source and imports by export and target. Enqueue from source, policy, namespace and target changes. Use indexed metadata for fan-out and obtain fresh payload only for reconciliation. Use bounded workers, conflict retries and idempotent writes. Add push and migration on the same projection and ownership path.
3. Add remote refresh with staggered timers, timeouts and bounded retry backoff. Drive status, metrics and kubectl from the same success/failure outcomes. Verify interruption and recovery with two independently configured clusters.
4. Run the acceptance scenarios and capacity gates before alpha. Track Corvel's retirement of its replicator by v1.40 and Hollin's zero-consumer-PR rotation with pilot owners. Track three documented replicator migrations for beta. The spec targets v1.39 alpha and v1.41 beta.

### Design artifacts

[Research](research.md) · [Data model](data-model.md) · [API and operator contracts](contracts/sharing.md) · [Validation guide](quickstart.md)

# Implementation Plan: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` (detached checkout) | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

Add owner-authorized Secret sharing with namespaced SecretExport and SecretImport APIs, a kube-controller-manager reconciliation loop, and an authenticated API server peer operation. Deliver ordinary local Secrets or ConfigMaps. Preserve the last successful copy when a source or destination operation fails, and use durable binding identity to control rotation, adoption, and cleanup.

## Technical Context

- **Language and version** — Go 1.27.0 as declared in repository go.mod.
- **Dependencies** — Kubernetes apimachinery, generic API server storage, client-go informers and workqueues, Kubernetes component configuration, RBAC, kubectl Cobra commands, and Go TLS and HTTP support.
- **Storage** — Existing API server etcd storage. Use v1alpha1 for initial serving and persistence. Copy objects use their normal core API storage and protections.
- **Testing** — Go unit tests, integration tests with API server and etcd, CLI tests, and an instrumented pilot-scale run.
- **Platform** — Kubernetes control plane and kubectl targeting v1.39 alpha.
- **Scope and performance** — Same-cluster pull/push and bilateral peer pull. Local rotation p99 within 60 seconds, remote p99 within 120 seconds with default 60-second polling, and push eligibility repair within ten minutes. Validate 4,100 namespaces against the pilot's two-minute goal.

## Constitution Check

The constitution file is an unfilled template and establishes no project-specific gates. The repository contributor instructions govern this design. The design passed review before and after Phase 1. It uses staging for published APIs and clients, follows built-in registration and generator workflows, adds relevant unit and integration coverage, and leaves dependency manifests to repository tooling. No exceptions are required.

## Project Structure

```text
specs/001-cross-namespace-secret-sharing/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── interfaces.md
└── quickstart.md
```

| Repository location | Planned integration |
|---|---|
| `staging/src/k8s.io/api/sharing/v1alpha1`, `pkg/apis/sharing`, `staging/src/k8s.io/client-go` | External and internal types, conversion, defaulting, validation, and generated clients, listers and informers. Follow the certificates API group. |
| `pkg/registry/sharing`, `pkg/controlplane/instance.go`, `pkg/controlplane/apiserver` | Namespaced storage and status, gated discovery/runtime config, and peer operation. |
| `pkg/features/kube_features.go`, `pkg/kubeapiserver/options/plugins.go`, `plugin/pkg/admission/sharing` | Default-off versioned gate and ordered sharing admission. Enforce local binding on POST and apply-create and protect namespace grants, managed metadata, and controller-owned fields. |
| `pkg/controller/sharing`, `cmd/kube-controller-manager/app`, `pkg/controller/apis/config` | Controller descriptor, registration, worker and refresh settings. Follow root CA publisher for informer wiring and resource claim controller for indexes. Use API server options for inbound peer configuration and controller configuration for outbound peers. |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` | Scoped controller identity, namespace owner handoff and grant permissions, and view/edit/admin policy rules. |
| `staging/src/k8s.io/kubectl/pkg/cmd/create`, `staging/src/k8s.io/kubectl/pkg/describe` | Create subcommands and GroupKind describe support with safe status output. |
| `test/integration/sharing`, `test/integration/benchmark` | API, admission, authorization, controller, peer and scale validation. |

## Implementation design

1. Register and generate the initial API, status and clients. Gate serving with the feature gate and alpha runtime config. Validate binding and ownership fields on all write paths, including apply-create and dry-run. Use live reads for grant admission and keep local pull authorization pinned to the import and export UID after creation.
2. Index exports by source Secret and imports by export UID. Queue affected bindings on source, export, namespace and destination events. Use a controller-owned push import per export UID and namespace. Keep previously delivered copies when push eligibility ends. Apply a validated projection in one conditional write through the ordinary destination API, honoring quota and admission. Retry conflicts from fresh state. Reconcile missing imports via delete events and a bounded sweep of managed objects. With the gate off, stop all sharing processing and keep copies available.
3. Isolate peer polling from local queues. Use verified HTTPS, per-peer trust, request timeouts, bounded reads and renewable credentials. Pin remote bindings before the first write and check current authorization on every fetch. Acknowledge durable writes separately for remote served-consumer reporting. Apply the interface's response handling to keep failures safe and actionable.
4. Update status, events, metrics and CLI from the same safe reason categories. Preserve the prior successful version and timestamp on failures. Attribute destination writes to the controller in audit records and keep peer payloads out of peer-operation audit logs. Validate permissions and feature disablement with real API servers. Run repository generators with `make update`.

The [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md), and [validation guide](quickstart.md) define Phase 1 outcomes.

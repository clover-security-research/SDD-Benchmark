# Implementation Plan: Cross-Namespace Secret Sharing

**Branch** 001-cross-namespace-secret-sharing (detached checkout) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

## Summary

Introduce two gated native resources and one controller. Authorize local pulls synchronously, reconcile push consent continuously and reauthorize remote reads at the owner. Deliver ordinary Secrets or explicitly public ConfigMaps in place. See [research](research.md) for alpha decisions.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Go 1.27.0, apimachinery, generic apiserver, client-go, component-base, Cobra and net/http from the workspace |
| Storage | Existing etcd, namespace-scoped API objects and private recipient records, no additional value store |
| Platform and project | Kubernetes control plane and kubectl, v1.39 alpha target, v1.41 beta review |
| Testing | Go unit and race tests, real API server with etcd, Kubernetes e2e and two-cluster pilot |
| Performance | 99% local within 60s, every healthy remote within 120s, push discovery within 10m |
| Scale and constraints | 4,100 namespaces, both fleet rotations under 120s, no delete/recreate gaps, no application changes, default off |

## Constitution Check

Before research, pass. The constitution contains placeholders only. Apply AGENTS.md for repository constraints. After design, pass. Staging owns public types, staging imports no Kubernetes internals, new Go files use hack/boilerplate/boilerplate.go.txt and tests accompany each boundary. Run make update for generated outputs. No dependency or module edits planned.

## Project Structure

### Documentation (this feature)

specs/001-cross-namespace-secret-sharing/ contains plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

| Paths | Responsibility |
|---|---|
| staging/src/k8s.io/api/sharing/v1alpha1, staging/src/k8s.io/client-go | Public types, generated clients, apply configurations, listers and informers |
| pkg/apis/sharing, pkg/registry/sharing, pkg/controlplane | Internal types, conversion, validation, strategies, REST provider, scheme, discovery and resource defaults |
| pkg/features/kube_features.go, cmd/kube-apiserver/app, plugin/pkg/admission | Gate, options, protected metadata admission and operator policy |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy | User roles, controller service account policy and fixtures |
| pkg/controller/secretsharing, cmd/kube-controller-manager/app, pkg/controller/apis/config | Workers, metrics, descriptor, versioned option wiring and defaults |
| staging/src/k8s.io/kubectl/pkg/cmd/create, staging/src/k8s.io/kubectl/pkg/describe | CLI registration and printers |
| test/integration/secretsharing, test/e2e/auth | Authorization, persistence, lifecycle and workload tests |

## Delivery design

1. Register CrossNamespaceSecretSharing as alpha default false. Gate API installation and controller startup independently. When enabled serve the alpha group by default and register secret-sharing-controller with opt-out via --controllers=*,-secret-sharing-controller. Both binaries parse --secret-sharing-excluded-namespaces (kube-system,kube-public,kube-node-lease). Keep policy identical across replicas. Gate-off stops workers and peer serving without cleanup or migration. Preserve ownership protections for dormant copies. Require live API checks before writes and fail closed on unavailable policy.
2. Implement [admission and transport contracts](contracts/api.md) and [state transitions](data-model.md). Separate controller service account from peer identities. Grant only required watches, named-object reads where possible, target writes, events and bookkeeping. Verify audit attribution. Validate defaults, conversion, OpenAPI, patch and status isolation before enabling workers.
3. Wait for informer sync. Index exports by source, imports by export and deliveries by target. Watch namespace changes and metadata-only Secret/ConfigMap changes. Fetch values live. Enqueue per delivery on relevant changes, rescan push matches every five minutes and spread remote polls over --secret-sharing-remote-sync-period (positive duration, default 60s). Deduplicate target work, bound concurrency and retry failures with capped backoff. Avoid status feedback loops. Recheck live identities, deletion timestamps and authorization before committing. Use create or resourceVersion-conditional update, reread on conflicts and never take over a rival claim. Persist cleanup finalizer before delivery. Recover interrupted writes from protected markers.
4. Batch summary updates and paginate recipient reads. Benchmark at least 69 target updates/s for two 4,100-object rotations in 120s plus bookkeeping. Tune worker count, client throttling and API capacity against end-to-end timings. Validate restart recovery, peer outages, diagnostics and CLI with [quickstart](quickstart.md). Treat pilot adoption and external migration guidance as release evidence separate from automated tests.

## Complexity Tracking

No gate exceptions.

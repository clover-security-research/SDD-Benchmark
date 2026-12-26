# Implementation Plan: Namespaced Admission Webhooks

**Branch**: detached HEAD · **Spec Kit feature**: 001-namespaced-admission-webhooks · **Date**: 2026-12-25 · **Input**: [Feature specification](spec.md)

## Summary

Deliver two namespace-scoped native admissionregistration resources and two kube-apiserver admission plugins behind the v1.39 alpha gate. Team administrators configure local or team-wide review. Platform-owned grants control membership, full-object disclosure, mutation and outbound credentials. The dispatch path reuses Kubernetes webhook rules, CEL and admission.k8s.io/v1 reviews. Lifecycle, recovery and evidence are exposed through standard API objects, kubectl, metrics, events and request audit.

## Technical Context

| Topic | Choice |
|---|---|
| Language and platform | Go 1.27.0 as pinned in go.mod, Kubernetes control plane and kubectl. |
| Dependencies | In-tree apimachinery, generic registry, etcd3, client-go, admission dispatchers, component-base metrics, Cobra and Go TLS/HTTP. |
| Storage | Native versioned resources with per-object etcd keys, status subresources and a transactionally maintained shared namespace count. Alpha requires no object migration. |
| Testing | Go unit tests, API round trips, kube-apiserver integration tests with etcd and instrumented HTTPS endpoints, kubectl command tests, admission latency comparison. |
| Scale and limits | Ten entries per configuration, default ten configurations across kinds per namespace. Verify 40 namespaces from one configuration and less than 1 ms added p99 for unmatched traffic. |
| Operational constraints | Preserve platform policy, avoid synchronous status writes during admission, observe credential rotation within five minutes and preserve storage across gate toggles. |

## Constitution Check

**Before research — pass.** The constitution file contains an unratified template with no project-specific gates. Apply the supplied Kubernetes contributor rules. Keep API sources in staging, avoid reverse imports into Kubernetes, use licensed Go files, relevant regression tests and repository generators.

**After design — pass.** The design uses the existing API group, registry, admission chain and client tooling. New functionality can use existing dependencies. Run make update for generated artifacts and review the generated diff. The isolation, concurrent capacity and latency acceptance gates below require implementation evidence before alpha can ship.

## Project Structure

| Repository path | Planned change |
|---|---|
| staging/src/k8s.io/api/admissionregistration/v1alpha1, pkg/apis/admissionregistration | External and internal objects/lists, scheme registration, defaults, conversions, validation and fuzz/round-trip coverage. Generate protobuf, deepcopy, OpenAPI and client-go typed clients, apply configs, listers and informers. |
| pkg/registry/admissionregistration, pkg/controlplane/instance.go | Namespace-scoped main/status strategies and storage provider, discovery aliases and gated per-resource enablement. Extend staging/src/k8s.io/apiserver/pkg/storage/etcd3 and registry adapters for atomic cross-kind capacity. |
| pkg/features, staging/src/k8s.io/apiserver/pkg/features, pkg/kubeapiserver/options, cmd/kube-apiserver/app/options | Register gate and flags, validate plugin configuration, add both default-enabled gated plugins to the ordered chain. |
| staging/src/k8s.io/apiserver/pkg/admission/{configuration,plugin/webhook}, pkg/kubeapiserver/admission | Typed configuration source, scoped index, membership fence, rules, CEL, dispatchers, dedicated outbound client, diagnostics, events and status reconciliation. Inject dependencies from kube-apiserver. |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/kubectl/pkg/{cmd,describe} | Bootstrap role aggregation, create, describe and pause commands. |
| staging/src/k8s.io/apiserver/pkg/{admission,audit}, test/integration/apiserver/admissionwebhook | Preserve per-call requester audit, register metrics, exercise the full chain with TLS servers and concurrent API clients. |

Feature design documents are [research.md](research.md), [data-model.md](data-model.md), [API contract](contracts/api.md), [platform contract](contracts/platform.md) and [quickstart.md](quickstart.md).

## Implementation sequence and acceptance gates

1. Land the gated type, API and storage surface (FR-001, FR-002, FR-008, FR-013). Test defaulting, validation boundaries, status isolation, simultaneous mixed-kind creates on two serving replicas, finalizer removal, deletion/recreation, role aggregation and disabled discovery.
2. Install the platform policy loader, trusted membership and endpoint resolver before enabling dispatch (FR-003–006). Use a shared consistent etcd revision for namespace and configuration indexes and progress notifications to establish a read fence. Revalidate revision-sensitive decisions on reinvocation. Exercise stale caches, excluded owners/targets, simultaneous transfers, authorized Secret delivery and credential rotation.
3. Integrate the mutator after cluster mutations and the validator in final validation (FR-004, FR-007). Keep service account, dry-run, oldObject, request options and userInfo semantics of the v1 review builder. Never derive delegated rights from the original requester's privileges. Verify deterministic ordering, both directions of IfNeeded, Namespace field restrictions and platform denial of invalid final objects.
4. Add scoped pause/repair, CLI and diagnostics (FR-009–012). Coalesce status asynchronously. Replicas submit latest completion observations with optimistic conflict handling. Exercise repeated failures, dual-kind name collisions, audit on denial, safe messages and automatic expiry.
5. Exercise the scenarios in [quickstart.md](quickstart.md) and benchmark before release. Measure SC-001 and SC-003 in partner trials using pre-adoption monthly policy counts, submission/enforcement timestamps and outage-to-recovery durations with platform-owned incidents tracked separately. Record the 40-namespace enforcement result and observed operator recovery for SC-002 and SC-005.

## Complexity Tracking

No constitutional exceptions. The storage transaction extension and membership read fence address independent correctness requirements. Their rejected alternatives are recorded in [research.md](research.md).

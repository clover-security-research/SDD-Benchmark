# Implementation Plan: Just-in-Time Workload Access

**Feature branch** 001-jit-workload-access | **Date** 2026-12-08 | **Spec** [spec.md](spec.md)

## Summary

Kubernetes v1.39 Alpha adds human-approved, time-limited, recorded workload sessions. Implement a default-off built-in API, a mandatory grant check at opted-in Pod streaming endpoints, grant lifecycle reconciliation, and a kubectl alpha workflow. Maintain ordinary exec, attach and port-forward syntax.

## Technical Context

| Area | Design |
|---|---|
| Language and platform | Go 1.27.0 from go.mod. kube-apiserver, kube-controller-manager and kubectl on their existing supported platforms. Node diagnostics initially use Linux nodes. |
| Dependencies | In-tree generic registry and etcd storage, RBAC, authentication, API machinery, controller workqueues, audit, component-base metrics, streaming proxy utilities and kubectl Cobra commands. |
| Storage | Existing etcd-backed control-plane storage for API objects, grant ledger and bounded recording chunks. |
| Testing | Go unit tests, real-etcd integration tests with two API servers, and kubectl streaming end-to-end and pilot drills. |
| Performance | At least 95% of staffed drills reach first session in under two minutes. End live sessions within 30 seconds. Bound chunks, buffers and quotas, and measure storage and admission load in tests. |
| Constraints | Current state and recording required for admission. Distinct stable human approval. Existing paths for disabled and non-opted-in namespaces. No new dependencies or node agent. |
| Scope | Six target kinds, three streaming operations, namespace policy, dedicated node approval, CLI and terminal credential, recording and 30-day default retention. |

## Constitution Check

**Before research.** .specify/memory/constitution.md is an unfilled template. Apply repository guidance on staging import direction, generated files, boilerplate and targeted tests.

**After design.** Pass. Public versioned types and client generation belong in staging. Internal storage and lifecycle logic belong in the core tree. Generate API and client artifacts through repository targets. The design uses existing dependencies and includes concurrency, compatibility and end-to-end validation.

## Project Structure

| Responsibility | Proposed location |
|---|---|
| Alpha gate and registration | pkg/features, pkg/controlplane, cmd/kube-apiserver/app |
| Public and internal API types, validation, conversions | staging/src/k8s.io/api/access/v1alpha1, pkg/apis/access |
| Storage, action REST and ledger | pkg/registry/access |
| Launch and enforce streaming | pkg/registry/core/pod/rest, staged apiserver/pkg/util/proxy for generic transport primitives |
| Roles and authorization | plugin/pkg/auth/authorizer/rbac/bootstrappolicy, pkg/kubeapiserver |
| Lifecycle, diagnostics, events and collection | pkg/controller/workloadaccess, cmd/kube-controller-manager/app |
| Alpha client workflow | staging/src/k8s.io/kubectl/pkg/cmd, staging/src/k8s.io/client-go |
| Validation | Adjacent unit tests, test/integration/workloadaccess, test/e2e/kubectl |

## Phase 0: Research

[Research decisions](research.md) resolve API and approval conventions, streaming interception, HA admission, credential scope, recording storage and the node boundary.

## Phase 1: Design and Contracts

1. Register the API and gate. Enforce owner-only writes, action-specific authorization, stable identity, target UID pinning and namespace policy. Reconcile active grant and proposed expansion independently. Treat expiration as a timestamp check even before reconciliation.
2. Integrate admission with authn/authz and core streaming. For the opted-in namespace, legacy RBAC cannot substitute for JIT admission. Use current-state evaluation for mode, request, target and operation, with a resource-version-guarded ledger commit as the admission point. Tie operation routing and the destination to the verified instance. Keep existing behavior outside JIT mode. Require consistent gate configuration across serving replicas during rollout.
3. Support recordable protocol negotiation for SPDY and WebSocket and preserve ordinary client compatibility. Use at most five seconds between current-state checks, five-second bounded check calls, and an independent fail-closed watchdog with a 20-second maximum since the last successful verification. Close downstream and upstream on termination. Open streams use the immutable session admission snapshot, while rechecks enforce terminal grant state and recording health.
4. Reconcile pending severity escalation, diagnostic environment lifecycle, attributable evidence, async notification retries and retention. Publish audit annotations at connect and durable start/end events with session ID. Use low-cardinality outcome and operation metrics. Apply certificate and credential secrecy to audit configuration and avoid recording payloads in logs.
5. Add CLI, terminal integration and rollout documentation. Validate policy, scope, the namespace and cluster node boundaries, and existing access behavior. Run [quickstart validation](quickstart.md) after implementation.

Design deliverables are the [data model](data-model.md) and [API, CLI and operational contract](contracts/workload-access.md).

## Complexity Tracking

No constitution exceptions identified.

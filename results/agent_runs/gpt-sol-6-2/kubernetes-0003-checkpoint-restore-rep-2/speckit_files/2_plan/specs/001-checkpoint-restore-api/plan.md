# Implementation Plan: Container Checkpoint & Restore API

**Feature branch** `001-checkpoint-restore-api` (Spec Kit identifier, detached checkout) | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add a built-in, off-by-default Kubernetes 1.39 Alpha API for capturing, importing, retaining, downloading, and restoring individual containers. Store runtime archives as digest-addressed OCI artifacts. Use the apiserver for policy and access, kube-controller-manager for reconciliation, and kubelet and CRI for execution. Require explicit support from destination runtimes for per-container restore.

## Technical Context

| Area | Design |
|---|---|
| Language/version | Go 1.27.0 as pinned in the checkout, protobuf for CRI |
| Dependencies | Kubernetes generic apiserver, code generators, client-go informers/workqueues, Cobra kubectl, CRI, OCI Distribution over TLS, existing digest and registry reference packages |
| Storage | Etcd for API metadata and internal coordination, OCI registry for archive bytes, bounded private node-local staging |
| Testing | Go package, apiserver and controller integration, Linux node e2e, and multi-node e2e with an authenticated registry and compatible runtimes |
| Platform | Kubernetes control plane and kubectl, Linux runtime nodes for capture and restore |
| Performance | 64 GiB default limit with bounded streaming memory, 60 s default probe interval with 10 s deadline, 40 warmed replicas at median readiness under 30 s in the reference fixture, migration within the available notice |
| Constraints | Require both checkpoint gates, independently authorize restoration and download, enforce Never before capture, protect held or shared content, fail closed without cold start |
| Scope | Three API resources, pod and Job integration, node/runtime integration, registry lifecycle, kubectl, component configuration and observability |

## Constitution Check

The constitution file is an unfilled template. There are no ratified gates to evaluate. The pre-research baseline uses the supplied Kubernetes contributor rules and existing built-in API, controller and component patterns.

Post-design review passes that baseline. Source API and CRI definitions live in staging, generated files are refreshed through repository update targets, and any new dependency requires the repository pin/vendor workflow. Unit, integration and runtime tests cover behavior at its normal entry points. The design specifies independent archive permissions, bounded I/O, and node access tied to assignments. No constitution exceptions are required.

## Project Structure

### Design artifacts

- [Research](research.md)
- [Data model](data-model.md)
- [API, CLI and runtime contracts](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

### Kubernetes source layout

| Area | Paths |
|---|---|
| Versioned types and generated clients | `staging/src/k8s.io/api/checkpoint/v1alpha1`, `staging/src/k8s.io/api/core/v1`, `staging/src/k8s.io/api/batch/v1`, `staging/src/k8s.io/client-go` |
| Internal API and validation | `pkg/apis/checkpoint`, `pkg/apis/core`, `pkg/apis/batch` |
| Serving, authorization, admission | `pkg/registry/checkpoint`, `pkg/controlplane`, `plugin/pkg/auth/authorizer`, `plugin/pkg/admission`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` |
| Reconciliation and registry transport | `pkg/controller/checkpoint`, `pkg/controller/job`, `pkg/checkpoint`, `cmd/kube-controller-manager/app` |
| Feature and component configuration | `pkg/features`, `pkg/kubelet/apis/config`, `staging/src/k8s.io/kubelet/config`, controller-manager and apiserver configuration |
| Node and runtime | `pkg/kubelet/server`, `pkg/kubelet/kuberuntime`, `staging/src/k8s.io/cri-api`, `staging/src/k8s.io/cri-client` |
| CLI and validation | `staging/src/k8s.io/kubectl/pkg/cmd`, colocated package tests, `test/integration`, `test/e2e_node`, `test/e2e` |

## Design by subsystem

1. **API and policy (FR-001, 002, 004, 010, 011, 014, 015, 018–020, 022).** Install storage in the built-in apiserver with status and separately authorized operations. Bind capture to a Pod UID and an assigned runtime instance. Validate immutable request fields, controlled status transitions, hold changes and destination grants. Configure the operator-selected cluster default by name. Install feature-dependent bootstrap RBAC and narrow node work operations.
2. **Capture, import and registry lifecycle (FR-002–009, 014–017, 019).** Reconcile requests with informers and rate-limited queues. Serialize work per container instance across API and direct capture. Pin the resolved store and persist publication state before a migration can commit. Share registry policy across capture, import, restore, probes, downloads and cleanup. Reconcile a durable archive ledger for reference acquisition and deletion, keeping finalizers until release or cleanup is confirmed.
3. **Restore and migration (FR-003, 010–013, 019).** Evaluate restore authorization and digest on every use, including cached data. Let normal admission, scheduling, sandbox setup and volume preparation run. Pass verified archive data and effective destination configuration to a capable runtime. Keep a waiting or failed container visible without invoking ordinary image startup. Integrate opted-in Jobs with the bounded preemption window and apply the matching completed checkpoint to the replacement Pod.
4. **Operator and user workflows (FR-017, 020, 021).** Add kubectl capture and verified download, typed configuration defaults and validators, low-cardinality metrics, reason-coded Events and coverage of archive access under standard audit rules.
5. **Release validation (SC-001–006).** Prove each journey with the assigned identity in a reference cluster. Exercise failure injection and concurrent cleanup in integration tests. Use real runtime fixtures for image and policy compatibility, destination-bound dependencies and resume semantics. Record fixture and environment details with the benchmark results.

Control-plane, node and OCI interfaces must be validated together. The per-container CRI restore capability requires runtime implementation and conformance before real restoration can pass the Alpha acceptance tests.

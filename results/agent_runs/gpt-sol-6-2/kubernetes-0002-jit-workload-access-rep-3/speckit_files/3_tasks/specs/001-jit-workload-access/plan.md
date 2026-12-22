# Implementation Plan — Just-in-Time Workload Access

**Feature branch identifier**: `001-jit-workload-access` (checkout is detached)  
**Date**: 2026-12-08  
**Specification**: [spec.md](spec.md)

## Summary

Add default-off v1.39 Alpha support for requesting, approving, using and auditing time-bound workload access. Enrolled namespaces enforce approved grants on existing exec, attach and port-forward commands. The kube-apiserver owns connect admission, allowance and recording. A Kubernetes controller handles lifecycle reconciliation, node diagnostic Pods, notifications and retention. Kubectl adds an opt-in management and replay command group.

## Technical Context

| Area | Plan |
| --- | --- |
| Language and version | Go 1.27.0 as declared by the checkout |
| Dependencies | apimachinery, apiserver generic registry and etcd storage, client-go, kubectl Cobra and streaming transports, Kubernetes Events, audit and component-base metrics |
| Storage | Existing etcd, using request and policy resources and separate internal recording records and chunks |
| Testing | Go package tests, real-etcd multi-apiserver integration tests, and end-to-end tests against a disposable Alpha cluster |
| Target | Kubernetes v1.39 Alpha control plane and existing kubectl clients for Pod sessions. Node diagnostics initially support Linux nodes. |
| Performance | Close open sessions within 30 seconds of termination. Achieve 95% of 20 pilot requests from filing to first usable session in under two minutes and validate recording pressure at configured bounds. |
| Constraints | Default-off gate plus operator authorization configuration and namespace enrollment. Fail closed on unavailable eligibility or recording. No new runtime service dependency. |
| Scope | Pod and controller targets, namespace policy, node diagnostics, request lifecycle, delegation, replay, notifications and observability |

## Constitution Check

**Before research** — The constitution is an unratified template with no project-specific gates. Apply the repository instructions for staged package boundaries, generator-owned files, boilerplate and relevant tests.

**After design** — The plan keeps Kubernetes API and client packages in staging, server implementation in the main tree, and changes to generated files in the standard update workflow. Integration coverage exercises identity, enrollment, streaming, state transitions and cross-server consistency. The design requires no new external dependencies or constitution exceptions.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `staging/src/k8s.io/api/access/v1alpha1/` | Proposed public types |
| `pkg/apis/access/`, `pkg/registry/access/`, `pkg/controlplane/` | Internal API, conversion, validation, registry and API group registration |
| `pkg/kubeapiserver/`, `pkg/registry/core/pod/rest/`, `pkg/features/` | Operator configuration and gate, authorization wrapper, Pod connect enforcement and recording |
| `pkg/controller/workloadaccess/`, `cmd/kube-controller-manager/` | Lifecycle and diagnostics reconciliation and controller wiring |
| `staging/src/k8s.io/client-go/`, `staging/src/k8s.io/kubectl/pkg/cmd/access/` | Generated clients and opt-in commands |
| `test/integration/workloadaccess/`, `test/e2e/` | Multi-server contract and end-to-end validation |

## Implementation sequence

1. Register the gated API group and policy, wire storage, owner-filtered reads and action authorization, and generate clients and schemas. Validate optimistic concurrency and identity rules (FR-002–005, FR-008, FR-013).
2. Wire enrollment and grant checks into all Pod connect routes. Add UID-based target resolution, atomic reservation and commit, recording and stream supervision. Exercise gate-off compatibility, transport parity, cross-server races and revocation (FR-001, FR-005–007, FR-010).
3. Add node target approval and constrained diagnostic Pods, then delegation with mandatory request binding. Exercise tenant isolation, unauthorized routes, lifecycle races and credential replay against narrowed and exhausted grants (FR-009, FR-012).
4. Reconcile expiry, escalation, cleanup and retention. Add Events, structured webhooks, metadata audit, metrics and read-authorized replay. Ship kubectl commands and migration guidance. Execute the validation guide (FR-011, FR-013–015, SC-001–005).

## Design artifacts

- [Research decisions](research.md)
- [Data model](data-model.md)
- [API and CLI contracts](contracts/access.md)
- [Validation quickstart](quickstart.md)

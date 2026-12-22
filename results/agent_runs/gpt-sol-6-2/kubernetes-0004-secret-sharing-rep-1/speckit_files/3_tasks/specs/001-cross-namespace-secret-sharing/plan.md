# Implementation Plan — Cross-Namespace Secret Sharing

**Spec Kit branch** `001-cross-namespace-secret-sharing` (detached checkout at `d576041686e`)  
**Date** 2026-12-09  
**Specification** [spec.md](spec.md)

## Summary

Add gated Kubernetes APIs for exporting selected Secret keys and importing them under local workload names. Deliver pull and opt-in push through a kube-controller-manager controller, including in-place migration and explicitly approved ConfigMap output. Support remote pull through an independently authorized API-server subresource and operator-configured peer trust. Document the [data model](data-model.md), [contracts](contracts/sharing.md) and [validation guide](quickstart.md).

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27.0 as pinned by the checkout |
| Dependencies | apimachinery, apiserver, client-go, component-base, kubectl and Go TLS/HTTP |
| Storage | Existing Kubernetes etcd-backed API storage for declarations, status and outputs. Alpha introduces no storage migration. |
| Testing | Go unit tests, real API-server and etcd integration tests, kubectl tests, two-peer HTTPS fixtures and a fleet benchmark |
| Platform | Kubernetes control plane and existing kubectl platforms |
| Project type | In-tree API, admission, controller and CLI |
| Performance | Local rotation p99 ≤60 s, remote p99 ≤120 s at default refresh, opted-in push delivery ≤10 min, full 4,100-namespace rotation <2 min |
| Constraints | Default-off v1.39 alpha, independent reconciliation toggle, retained outputs on disable, payload-free diagnostics |
| Scope | Secret and ConfigMap outputs, local pull, local push and remote pull |

## Constitution Check

**Before research.** The constitution file contains only template placeholders. Repository instructions provide the applicable checks. Use native APIs and staging modules, keep changes focused, add behavior-driven tests and generate derived artifacts using Kubernetes targets.

**After design.** The design uses existing dependencies, storage, controller lifecycle, test harnesses and generators. Public definitions and clients live in staging without importing root Kubernetes packages. Implementation must include standard Go headers and obtain generated changes through `make update`. No exception is needed.

## Project Structure

| Path | Planned change |
|---|---|
| `staging/src/k8s.io/api/sharing/v1alpha1/`, `pkg/apis/sharing/` | Public and internal schema, defaults, conversion and validation |
| `pkg/registry/sharing/`, `pkg/controlplane/`, `pkg/features/` | REST provider, status and peer fetch storage, runtime config and alpha feature gate |
| `plugin/pkg/admission/`, `pkg/kubeapiserver/options/`, `cmd/kube-apiserver/app/` | Built-in admission, protected fields and inbound peer configuration |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` | Role aggregation and dedicated controller permissions |
| `pkg/controller/secretsharing/`, `cmd/kube-controller-manager/app/`, `pkg/controller/apis/config/` | Queues, materialization, peer transport, metrics and component configuration |
| `staging/src/k8s.io/client-go/`, `staging/src/k8s.io/kube-controller-manager/config/` | Generated client surfaces and versioned controller configuration |
| `staging/src/k8s.io/kubectl/pkg/cmd/create/`, `staging/src/k8s.io/kubectl/pkg/describe/` | Create commands and import describer |
| `test/integration/secretsharing/`, `test/e2e/` | API authorization, lifecycle, CLI workflow and fanout coverage |

## Design and Verification

1. Register sharing storage and its status and fetch subresources. Wire defaults, structural validation, authz and feature discovery. Gate admission so disabling the API preserves ordinary access to existing outputs.
2. Bind local imports on create. Reconcile against live authorization inputs where necessary, transform and validate the complete target before a conditional write, then report the observed result. Use the export UID, source key policy and target provenance to guard every refresh. When eligibility changes, queue affected bindings and destinations. Use a timer for bootstrap expiry even without object changes.
3. Queue push work by export UID and destination. Watch namespace labels and creation, source metadata, imports and managed targets. Rate-limit fanout and coalesce consumer status by export. Benchmark update throughput and the encoded status size before declaring pilot readiness.
4. Wire peers through API-server authentication, independent subresource authorization and per-fetch owner grants. Use bounded requests, per-peer concurrency and jittered retry. Fail closed on peer identity, redirect and TLS validation. Test credential routing through two TLS fixtures.
5. Add kubectl create and describe, status/events, role aggregation and operational metrics. Test with edit and view identities lacking peer privileges. Check audit policy coverage, including ConfigMap write bodies.
6. Run the validation guide against feature-enabled and disabled control planes. Measure fleet p99 and last-copy latency separately. Treat pilot rollout outcomes and third-party migration documentation as adoption checks.

Research decisions and the provisional push label are recorded in [research.md](research.md).

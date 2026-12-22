# Implementation Plan — Container Checkpoint & Restore

**Feature branch** `001-container-checkpoint-restore` (Spec Kit identifier, detached checkout)  
**Date** 2026-12-09  
**Input** [Feature specification](spec.md)

## Summary

Add gated Alpha checkpoint, store and restore APIs to Kubernetes. The control plane authorizes and coordinates capture, import, transfer and retention. The kubelet captures the assigned container through CRI and restores a verified archive using destination configuration. kubectl submits capture requests and retrieves verified archives through the API server.

## Technical Context

| Item | Plan |
|---|---|
| Language and version | Go 1.27.0 per root go.mod, staged Protobuf CRI and Kubernetes API generators |
| Dependencies | apimachinery, generic apiserver, client-go, component-base feature gates and metrics, Cobra, CRI client, OCI Distribution over HTTPS, qualified CRIU-backed runtimes |
| Storage | etcd-backed API state and digest coordination, OCI registry for archives, protected kubelet staging and cache |
| Testing | Go unit tests, API/controller integration tests, auth tests, CRI fixtures, Linux node E2E and workload acceptance |
| Target | Kubernetes v1.39 Alpha control plane and Linux nodes with compatible runtimes |
| Project type | Existing Kubernetes control plane, kubelet and kubectl monorepo |
| Performance | Forty replicas sharing one archive, median warm readiness within 30 seconds with local cache, store updates visible within 70 seconds under defaults |
| Constraints | Default 64 GiB bound, streaming with backpressure, one capture per container instance through upload, strict authorization and digest verification, no cold fallback |
| Scope | Namespaced checkpoint and team stores, cluster defaults, Pod and workload restore, Job recovery, retention, retrieval, metrics/events/audit |

## Constitution Check

**Before research** — The constitution file is an unfilled template. Apply the repository instructions as concrete gates: existing package boundaries, staged public modules, generated files produced through repository tooling, Go license headers and targeted regression coverage.

**After design** — The design uses existing Kubernetes API, controller, kubelet, CRI and kubectl boundaries. Public types and clients remain staged. Run `make update` for generated files and the repository pin/vendor scripts if a dependency change becomes necessary. Review feature-gate skew, authorization, runtime qualification, cleanup races and acceptance tests before Alpha enablement. No constitution exception is required.

## Project Structure

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── contracts/checkpoint.md
└── quickstart.md

staging/src/k8s.io/
├── api/                  # checkpoint/v1alpha1 and core Pod fields
├── client-go/            # generated clients, informers and listers
├── cri-api/              # runtime request, response and capability schema
├── cri-client/           # client and fake runtime support
├── kubelet/              # versioned kubelet configuration
└── kubectl/pkg/cmd/      # checkpoint and download commands
pkg/
├── apis/                 # internal checkpoint/core types and validation
├── controlplane/         # API group installation
├── controller/           # checkpoint reconciliation, retention and Job integration
├── features/             # feature gate and dependency
├── kubeapiserver/        # storage configuration
├── kubelet/              # capture worker, transfer cache and restore startup
└── registry/             # REST strategies, archive and operation endpoints
plugin/pkg/               # admission and node/RBAC authorization
cmd/kube-controller-manager/app/
test/integration/
test/e2e_node/
test/e2e/
```

**Structure decision** — Add checkpoint-specific packages under existing API, registry and controller roots. Keep registry transport reusable by the server and kubelet with narrow credential interfaces. Follow the current apiserver storage provider, TTL controller and kubelet runtime manager patterns.

## Integration Design

| Requirements | Implementation and verification |
|---|---|
| FR-001, FR-002, FR-015 | Register gated resources, defaulting, status strategies, Pod/template validation and RBAC. Test scope, source exclusivity, immutability, disabled and skewed components, metadata versus archive privileges and the unchanged legacy authorization. |
| FR-003–FR-006 | Reconcile source identity and assignment, serialize capture through upload and publish only verified immutable descriptors. Validate imports through the same transport and supported format parsers. Test all container classes, replacement, opt-out while queued, oversize, cancelled upload, stale assignment and restart recovery. |
| FR-007, FR-008 | Validate a single cluster default with transactional default ownership and reconcile stores from current configuration and Secrets. Probe within the defined budget and sanitize diagnostics. Exercise reconfiguration, token and redirect boundaries and readiness recovery. |
| FR-009–FR-011, FR-017 | Admit references and enforce destination identity and policy against effective runtime settings. Integrate the restore branch in kubelet's shared container startup and qualify the CRI extension. Exercise authorization revocation on warm caches, incompatible images and mount layout, required security constraints and zero entrypoint execution on failure. |
| FR-012–FR-014 | Use hold-aware deletion validation and finalizers, coordinated OCI cleanup, streamed download and verified CLI publication. Exercise fake-clock 400-day holds, concurrent transfers, registry failures and digest mismatch. |
| FR-004, FR-016 | Integrate bounded Job shutdown handoffs and migration stop authorization. Emit specified events, bounded-label counters and histograms, and audit API verbs/subresources. Test success and deadline/failure without premature source stop. |

See [research decisions](research.md), [data model](data-model.md), [interface contract](contracts/checkpoint.md) and [validation guide](quickstart.md).

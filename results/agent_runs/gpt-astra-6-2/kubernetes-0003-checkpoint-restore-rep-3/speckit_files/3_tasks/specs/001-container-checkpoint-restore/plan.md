# Implementation Plan: Container Checkpoint and Restore

**Feature** `001-container-checkpoint-restore` · **Checkout** detached at `d576041686e` · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Deliver the v1.39 Alpha as a built-in Kubernetes API. A namespaced request binds to one running container instance or imports a registry artifact. The API server owns admission, storage and authorized downloads. Controllers reconcile assignment, registry health, lifetimes and Job replacement. The kubelet captures an assigned instance and resumes a verified checkpoint inside the destination Pod sandbox.

## Technical Context

| Area | Design |
| --- | --- |
| Language and platform | Go 1.27.0 per go.mod, Kubernetes monorepo and staged modules. Linux checkpoint-capable nodes, ordinary Kubernetes clients on supported client platforms. |
| Dependencies | Generic API server, etcd, API machinery, client-go informers/workqueues, component-base metrics, kubectl/Cobra, CRI v1 and a checkpoint-capable runtime. Use the registry HTTP distribution protocol with bounded streaming I/O. |
| Storage | etcd holds metadata and reconciliation state. HTTPS registries hold archives. Node scratch and a bounded, digest-indexed cache use the configured checkpoint directory. |
| Scale and latency | Stream up to 64 GiB by default. Deduplicate concurrent verified downloads per node. Benchmark all 40 warm replicas, targeting median Ready time ≤14 s against the recorded 7m40s baseline. Exercise migration under two minutes’ notice. |
| Verification | Table-driven Go tests, API integration tests with real authorization and etcd, fake clocks, TLS registry fixtures, Linux node and multi-node e2e against both runtime families. |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains template placeholders and defines no ratified gates. The applicable repository gates pass at design review. Public API sources live in staging, staging dependencies point outward only, new Go sources carry the project license, and changes to generated types, protobufs and clients go through `make update`. Dependency changes, if needed, use the repository pin and vendor scripts.

After design, the contracts, data model and validation guide follow those gates. Runtime support and the performance targets require implementation-time verification. No exception to repository rules is required.

## Project Structure

| Location | Responsibility |
| --- | --- |
| `staging/src/k8s.io/api/checkpoint/v1alpha1`, `pkg/apis/checkpoint`, `pkg/registry/checkpoint` | Versioned and internal types, conversions/defaults, validation, REST strategies, status and archive. Wire discovery and storage in `pkg/controlplane`. |
| `staging/src/k8s.io/api/core/v1`, `pkg/apis/core`, `pkg/api/pod` | Container restore reference, template propagation, field dropping and Pod update validation. |
| `pkg/features`, `pkg/controller/checkpoint`, `pkg/controller/job`, `cmd/kube-controller-manager` | Gates, configuration, checkpoint lifecycle and opt-in replacement. |
| `pkg/kubelet`, `pkg/kubelet/kuberuntime`, `staging/src/k8s.io/cri-api`, `staging/src/k8s.io/cri-client` | Instance binding, node work queues, legacy endpoint policy, gated runtime restore, cache and cleanup. |
| `plugin/pkg/auth/authorizer/node`, `plugin/pkg/admission/noderestriction`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy` | Node relationships, status boundaries and bootstrap roles. |
| `staging/src/k8s.io/kubectl/pkg/cmd`, `staging/src/k8s.io/client-go` | Capture/download commands and generated client surfaces. |
| `test/integration`, `test/e2e_node`, `test/e2e` | API, runtime and cross-node behavior. |

Feature documents live alongside this plan. [Research](research.md) records design choices, the [data model](data-model.md) defines ownership and transitions, the [contracts](contracts/interfaces.md) define observable interfaces, and the [quickstart](quickstart.md) gives validation scenarios.

## Implementation sequence

1. Establish disabled-by-default discovery, schemas, validation, storage strategies and generated clients. Exercise gate downgrade and previously stored fields. Scope operator configuration and bootstrap permissions before exposing object data.
2. Implement store probes and the bounded registry transfer layer, then deliver capture, import, digest verification and authorized download. Pin the instance before queueing. Make upload completion durable before publishing Completed.
3. Add finalization, reference coordination and fake-clock retention coverage before allowing managed deletion. Exercise controller restart at each external side effect.
4. Add runtime capability and compatibility checks and the restore path in the normal Pod sync loop. Exercise destination admission and mount isolation before enabling template fan-out.
5. Integrate migration with source stop and Job replacement after durable completion. Add telemetry, audit assertions, runtime compatibility trials and timed acceptance runs.

## Complexity Tracking

No constitution violations require a waiver.

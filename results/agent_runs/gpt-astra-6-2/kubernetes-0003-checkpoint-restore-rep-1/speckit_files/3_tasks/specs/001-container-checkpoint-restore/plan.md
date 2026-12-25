# Implementation Plan: Container Checkpoint and Restore

**Feature** `001-container-checkpoint-restore` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Expose kubelet container capture through a namespaced alpha API, persist one unchanged runtime archive in OCI storage, and resume verified content through the normal Pod lifecycle. The API server owns admission and download authorization, controllers coordinate durable assignments and retention, and the assigned kubelet performs runtime operations. A compatible external runtime is required for restore.

## Technical Context

| Aspect | Design |
| --- | --- |
| Language and dependencies | Go 1.27.0, Kubernetes apimachinery, generic REST storage, client-go informers/workqueues, Cobra, component-base metrics, CRI v1 protobuf, OCI image-spec and Go HTTP transport |
| Storage | etcd for metadata and coordination, HTTPS OCI repository for archives, bounded temporary storage and verified digest cache on Linux nodes |
| Deployment | Built-in API server, controller manager, scheduler, kubelet and kubectl. Disabled-by-default v1.39 alpha gate ContainerCheckpointAPI depends on ContainerCheckpoint. |
| Scale and timing | Stream up to 64 GiB by default with bounded buffers. Coalesce concurrent fetches of one digest on each node. Measure median readiness for 40 replicas against 14 seconds and migration against a two-minute notice. |
| Tests | Package tests with fake clocks, CRI fakes and TLS registry fixtures, API integration with real etcd/RBAC/admission, Linux node and cluster e2e with a checkpoint-capable runtime |

## Constitution Check

Before research, .specify/memory/constitution.md contains an unratified template with no project-specific gates. Repository instructions apply. After design, the staging APIs form the dependency boundary, generated code comes from make update, and the proposed tests cover concurrency, authorization and runtime behavior. No exceptions required. New Go files use repository boilerplate. If dependencies change, use the repository pin and vendor scripts.

## Project Structure

The [research](research.md), [data model](data-model.md), [API and runtime contracts](contracts/interfaces.md) and [validation guide](quickstart.md) accompany this plan.

| Integration and implementation order | Source locations and deliverable |
| --- | --- |
| 1. API and configuration (FR-01, 09, 13, 23, 27) | Define staged types in staging/src/k8s.io/api/{checkpoint/v1alpha1,core/v1,batch/v1}, internal types/validation/defaulting in pkg/apis, registry and status strategies in pkg/registry/checkpoint. Register storage in pkg/controlplane and gate/version dependencies in pkg/features/kube_features.go. Wire versioned component config, external/internal conversion, OpenAPI, protobuf, apply configs, typed clients, listers and informers through repository generators. |
| 2. Access, store and lifecycle (FR-07–12, 19–24, 26) | Add checkpoint controller under pkg/controller, register in cmd/kube-controller-manager. Share OCI descriptor and transport code across server, controller and node. Use pkg/credentialprovider for Secret/provider lookup. Implement stream getter in registry storage. Extend bootstrap RBAC and node graph under plugin/pkg/auth/authorizer and admission under plugin/pkg/admission. |
| 3. Capture and restore (FR-01–06, 13–18) | Add assigned work reconciliation in pkg/kubelet, CRI plumbing in staging/src/k8s.io/{cri-api,cri-client}, pkg/kubelet/container and pkg/kubelet/kuberuntime. Keep the existing kubelet HTTP entry point compatible. Integrate verified restore into normal sandbox/container creation, status and event handling. |
| 4. Reclaim (FR-05) | Add bounded notice before victim deletion in pkg/scheduler/framework/preemption/executor.go. Reconcile the durable handoff and inject restoreFrom only on the corresponding new Pod in pkg/controller/job/job_controller.go. |
| 5. CLI and telemetry (FR-24–28) | Register the checkpoint Cobra command in staging/src/k8s.io/kubectl/pkg/cmd. Instrument transfer/restore, controller and probe paths. Integrate API audit at metadata level to avoid capturing archive bodies. |
| 6. Verification | Exercise unit tests beside each component, test/integration for built-in API and authorizers, test/e2e_node for CRI and test/e2e for namespace, rollout, Job and storage lifecycle scenarios. Follow quickstart.md. |

**Skew and rollback.** Gate alpha discovery/storage and component workers. Follow Pod field-drop conventions for new submissions and preserve stored fields on updates. Require a positively identified capable node/runtime before binding restore workloads (scheduler filter backed by node capability). Reject restore on an incapable node even on direct binding. Drain active transfers and complete retention/GC obligations before disabling the API. Exercise old clients, disabled nodes and legacy nodes/checkpoint with the new gate off.

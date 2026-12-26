# Implementation Plan — Container Checkpoint and Restore

**Branch** `001-container-checkpoint-restore` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Input** [specification](spec.md)

## Summary

Introduce a gated native checkpoint API for v1.39 Alpha. Controllers resolve stores, register imports and own retention. Assigned kubelets capture and upload, then restore through an explicit CRI operation. Keep archive bytes in OCI registries and stream authorized downloads through the API server.

## Technical Context

| Dimension | Selection |
|---|---|
| Language and dependencies | Go 1.27.0, apimachinery, generic registry, client-go informers and workqueues, component-base metrics, Cobra, gRPC/protobuf, standard HTTP/TLS and tar packages |
| Storage | etcd API metadata and coordination Leases, HTTPS OCI registry, private node scratch and bounded digest cache |
| Target and scope | Kubernetes control plane, Linux kubelets with compatible checkpoint runtimes, kubectl, three resources and core/batch workload extensions |
| Testing | Go table tests, fake clocks and CRI, httptest TLS registries, real etcd integration, Ginkgo node and cluster e2e |
| Performance | Stream with bounded buffers up to 64 GiB by default. Coalesce same-node fetches. Measure 40 warm replicas at median readiness ≤15 s against 460 s cold, migration within 120 s and first probe within 60 s |
| Constraints | Explicit opt-in, unchanged legacy endpoint, trusted registry retention and runtime plugins, no cold fallback or volume snapshots. No guarantee of live socket continuity |

## Constitution Check

Before research — PASS. The constitution is an unratified placeholder with no binding gates. Apply repository constraints on staging boundaries, generation, licensing and focused tests.

After design — PASS. Public types and CRI interfaces live in staging without reverse imports. Use repository boilerplate for new Go files and `make update` for generated clients, conversions, protobuf, OpenAPI, fixtures and formatting. Verify generated diffs and run `make verify`. No new module planned. If needed use `hack/pin-dependency.sh` and `hack/update-vendor.sh`. No exceptions.

## Project Structure

### Documentation

[Research](research.md) · [Data model](data-model.md) · [API and transfer contracts](contracts/interfaces.md) · [Validation](quickstart.md). Task generation is separate.

### Source code and integration order

1. **API foundation (FR-01–04, 12, 16–17).** Add staged types in `staging/src/k8s.io/api/{checkpoint/v1alpha1,core/v1,batch/v1}`, internal types, conversions and validation in `pkg/apis/{checkpoint,core,batch}`, scheme installation and clients in the existing code generation pipeline. Register `pkg/registry/checkpoint/rest` in `pkg/controlplane/instance.go` and conditional version defaults in `pkg/controlplane/apiserver`. Wire gates in `pkg/features`. Test direct Pods and all template strategies before pruning, including patches and apply.
2. **Authorization and storage (FR-08–11, 13, 19–22).** Extend `plugin/pkg/auth/authorizer/{node,rbac/bootstrappolicy}` and `plugin/pkg/admission/noderestriction`. Implement archive streaming in resource REST storage. Share transport in `pkg/checkpoint/registry`. Wire configuration through component options, versioned configuration and validation. Require all replicas to agree on defaults.
3. **Reconciliation (FR-03–11, 16–18).** Register `pkg/controller/checkpoint` in `cmd/kube-controller-manager/app`. Index by Pod UID, assigned node, store UID and canonical manifest. Requeue on Secret/store changes, deadlines and retryable errors. Rebuild from persisted status after leadership change. Keep probe and cleanup queues independent of long transfers.
4. **Node and Job (FR-03–06, 12–15).** Connect `pkg/kubelet` Pod sync, status and `pkg/kubelet/kuberuntime` to staged `cri-api` and `cri-client` including fakes. Extend `pkg/controller/job/job_controller.go` replacement accounting. Validate runtime adapters on real hosts before enabling. Keep ordinary scheduling and admission.
5. **Client and operations (FR-19, 23–24).** Register Cobra commands in `staging/src/k8s.io/kubectl/pkg/cmd` using generated client-go and REST streams. Instrument owning components, exercise audit policy and events. Add colocated unit tests, `test/integration/checkpoint`, `test/e2e_node` and `test/e2e/checkpoint` scenarios per quickstart.

## Complexity Tracking

No constitutional violations. The external runtime implementation and registry retention configuration are deployment dependencies.

# Implementation Plan: Container Checkpoint and Restore

**Branch** `001-container-checkpoint-restore` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

## Summary

Add a gated native checkpoint API for v1.39 alpha. Controllers coordinate ownership, registry lifecycle and Job recovery. Kubelets capture and restore through CRI. Keep archive bytes outside etcd. Deliver capture, reusable restore and evidence retention first, then team diagnostics, Job automation and external import.

## Technical Context

- **Language and dependencies** — Go 1.27.0, apimachinery, generic apiserver, client-go informers and workqueues, component-base metrics, Cobra, CRI v1 gRPC and Go HTTP/TLS.
- **Storage** — etcd metadata, HTTPS OCI registry, private kubelet scratch and verified cache under the existing checkpoints directory.
- **Platform and scope** — Kubernetes control plane, kubectl and compatible Linux nodes. External runtime and registry support required. No scheduler placement changes, volume snapshots or TCP repair controls.
- **Testing** — Go table and race tests, fake clock and TLS registry, real API server with etcd, fake CRI and Ginkgo node/cluster trials.
- **Performance** — Stream with bounded buffers, enforce 64 GiB default, coalesce concurrent digest fetches per node. Test 40 replicas at median readiness ≤15 s against 460 s cold, durable upload within 120 s and 400-day simulated holds.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no active gates. Apply repository contributor rules. After design, pass. Versioned sources remain in staging without reverse imports. Use the Go boilerplate, make update for generated outputs and repository dependency scripts for any module changes. Include meaningful tests at each boundary. No exceptions.

## Project Structure

### Documentation

Under specs/001-container-checkpoint-restore see [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md) alongside this plan and the spec.

### Source code and integration sequence

1. **API foundation (FR-01–03, 12–14)**. Add staging/src/k8s.io/api/checkpoint/v1alpha1, core/v1 Container field and internal pkg/apis/{checkpoint,core} conversions, defaults and validation. Register schemes, storage encoding, discovery and pkg/registry/checkpoint in pkg/controlplane/instance.go. Regenerate protobuf, OpenAPI, deep copies, client-go clients, apply configs, listers and informers. Wire pkg/features, cmd/kube-controller-manager, kubelet config and API enablement. Test round trips, templates and skew. Upgrade nodes before accepting intent because older binaries may ignore fields. Drain restore users and finish holds/cleanup before disabling.
2. **Access and lifecycle (FR-04–05, 17–22)**. Extend plugin/pkg/auth/authorizer/{rbac/bootstrappolicy,node} and plugin/pkg/admission/noderestriction. Add scoped assignment discovery, status checks and archive streaming. Build pkg/controller/checkpoint reconcilers with informer indexes, delayed queues, UID preconditions and conflict retries per [model](data-model.md). Exercise simultaneous requests, restarts, deletion and RBAC in test/integration/checkpoint.
3. **Transfers and capture (FR-06–11, 19)**. Share OCI transport in pkg/checkpoint across apiserver, controller and kubelet. Add controller transfer listener with mutual TLS, operator-configured address and CA, leader routing and assignment validation. Implement pkg/kubelet capture worker, staged kubectl/pkg/cmd/checkpoint commands and root registration. Test interrupted streams, credential isolation, policy races and cleanup.
4. **Restore (FR-13–16)**. Extend staging/src/k8s.io/{cri-api,cri-client} including fakes. In pkg/kubelet/kuberuntime/kuberuntime_container.go branch before CreateContainer, retaining sandbox, volume and resource preparation. Requeue waiting Pods on checkpoint changes and timed retries. Test missing plugins, stale cache and zero ordinary starts. Validate runtime partners in test/e2e_node.
5. **Automation and operations (FR-06, 08, 11, 22–23)**. Integrate pkg/controller/job replacement and kubelet termination coordination, probe and import workers, events, audit tests and component metrics. Run test/e2e checkpoint scenarios and partner trials per quickstart. Review trusted namespace and registry assumptions before rollout.

## Complexity Tracking

No constitution violations. External runtime delivery and partner performance remain validation dependencies.

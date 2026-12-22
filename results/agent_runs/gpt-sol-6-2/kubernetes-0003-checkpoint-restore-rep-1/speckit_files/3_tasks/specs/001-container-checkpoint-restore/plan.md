# Implementation Plan — Container Checkpoint & Restore API

**Feature** — 001-container-checkpoint-restore · **Checkout** — detached at d576041686e · **Date** — 2026-12-09 · **Spec** — [spec.md](spec.md)

## Summary

Add the opt-in v1.39 Alpha API for capturing, importing, downloading and restoring container checkpoints. Use Kubernetes API machinery for lifecycle and authorization, kubelet and CRI for runtime operations, and OCI distribution for archive storage.

## Technical Context

| Area | Approach |
| --- | --- |
| Language and dependencies | Go 1.27 as declared in go.mod, Kubernetes API machinery, client-go, Cobra, CRI v1 and OCI Distribution over HTTPS |
| Storage | etcd for API state and reference claims, OCI repository for archives, restricted kubelet disk for bounded temporary files and cache |
| Platform and project | Kubernetes control plane and kubectl, with runtime operations on qualified Linux nodes |
| Testing | Go unit tests, API integration, node e2e, two-node cross-namespace e2e and representative operator usability trials |
| Performance | 40 compatible cross-namespace replicas, representative median readiness at most 30 seconds, probe recovery within 70 seconds |
| Constraints | Stream archives with a 64 GiB default limit, use a 60-second probe interval and 10-second deadline, serialize capture through upload, enforce forensic hold and live restore authorization |

## Constitution Check

**Before research** — The constitution contains only template placeholders. Apply the repository contributor guidance on generated files, dependency management, staging and relevant tests.

**After design** — The feature uses native API registration, staged public APIs and clients, existing component configuration and established Go test suites. Add Go boilerplate to new source and use make update to regenerate API, protobuf, client, OpenAPI and related outputs. If dependencies are needed, use hack/pin-dependency.sh and hack/update-vendor.sh. No gate exceptions identified.

## Project Structure

| Ownership | Repository paths |
| --- | --- |
| Feature gates and component settings | pkg/features, pkg/kubelet/apis/config, staging/src/k8s.io/kubelet/config, pkg/controller/apis/config, staging/src/k8s.io/kube-controller-manager/config |
| New API and storage | staging/src/k8s.io/api/checkpoint/v1alpha1, pkg/apis/checkpoint, pkg/registry/checkpoint, pkg/controlplane, staging/src/k8s.io/client-go |
| Pod field and template integration | staging/src/k8s.io/api/core/v1, pkg/apis/core and existing workload template admission and storage paths |
| Authorization and policies | plugin/pkg/auth/authorizer/node, plugin/pkg/admission/noderestriction, plugin/pkg/auth/authorizer/rbac/bootstrappolicy |
| Runtime and lifecycle | pkg/kubelet, pkg/kubelet/kuberuntime, staging/src/k8s.io/cri-api, pkg/controller/checkpoint, pkg/controller/job, pkg/kubelet/nodeshutdown |
| CLI and tests | staging/src/k8s.io/kubectl/pkg/cmd, test/integration, test/e2e, test/e2e_node |

## Implementation Approach

1. Register the alpha resources, storage strategies, status and archive routes. Gate discovery and user writes, enforce dependency on ContainerCheckpoint, and apply standard feature-disabled handling to Pod and template fields. Preserve stored objects across gate toggles. Wire explicit archive, forensic and grant permissions, narrow node authorization and normal audit. Cover regular, init and ephemeral targets.
2. Implement store probes and transport policy, scoped read/write credential resolution, import verification, byte limits, and retention reconciliation. Bind work to the resolved store UID and repository, allow credential rotation, and reconcile ambiguous publications by attempt ID. Introduce a durable per-artifact claim before exposing completion. Serialize claim acquisition with deletion, retain claims through holds, and retry cleanup via a finalizer. Fail repository identity edits while referenced or require creating a new store.
3. Resolve capture Pod UID, node and running container ID before assigning work. Fence capture and migration stop by that identity. Share capture policy and serialization with legacy capture while retaining legacy authorization. Persist verified publication while Uploading before authorizing migration stop. Confirm the stop before exposing a completed migration and suppress cold restart of that source instance. Use bounded node-shutdown notice, reserving time for normal teardown. Keep failure and expiry on the ordinary Job path.
4. Resolve restore through a live bound-Pod check. Verify immutable identity, required base image and tar digest on every use. Have the runtime prepare in the destination sandbox and report effective settings before any process executes. Validate policy and destination resources, recheck source approval, then start. Record CheckpointNotReady or RestoreFailed without cold fallback. Reuse the Job controller's normal accounting and inject references into eligible replacement Pods only.
5. Add kubectl capture and verified atomic download. Plumb aggregate metrics and safe Events for capture, upload, import, cleanup and restore. Exercise authorization denial, gate-off behavior, identity fencing, probe timing and races, network and registry failure, retry and restart recovery, and real runtime interoperability.

## Design Artifacts

- [Research decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [External interfaces](contracts/interfaces.md)
- [Validation quickstart](quickstart.md)

# Implementation Plan: Container Checkpoint & Restore API

**Branch**: `001-container-checkpoint-restore` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-container-checkpoint-restore/spec.md`

## Summary

Add an alpha, API-driven checkpoint lifecycle on top of the existing node-local container checkpoint capability. Introduce built-in checkpoint APIs for checkpoint records and registry stores, a container `restoreFrom` reference, status-driven capture/import/store/retention controllers, a Kubernetes archive streaming interface backed by OCI Distribution, kubelet integration with the existing CRI `CheckpointPod` and `RestorePod` calls, and `kubectl checkpoint` commands. Keep the existing kubelet checkpoint endpoint and its authorization behavior intact. The API feature is guarded by a new off-by-default gate that depends on the existing `ContainerCheckpoint` gate.

The control plane owns registry credentials and registry access. Kubelets stage and verify archives locally, then ask CRI to capture or restore process state. Checkpoint data is streamed through a dedicated API-server archive subresource; archive bodies never enter etcd. The archive store uses content-addressed OCI artifacts, with digest verification before an object is reported ready or a download is returned.

## Technical Context

**Language/Version**: Go; Kubernetes versioned Go APIs and generated clients follow the repository's current toolchain.

**Primary Dependencies**: Existing Kubernetes API machinery, client-go/controller patterns, CRI v1 runtime API, and a small OCI Distribution client package. This checkout has OCI image-spec and digest support but no registry push/pull client; add and vendor a maintained dependency only through `hack/pin-dependency.sh` and `hack/update-vendor.sh` after reviewing licensing and compatibility.

**Storage**: API objects in etcd; checkpoint archive bytes in an OCI-compatible registry. Kubelet uses a restricted node-local staging directory under its root directory and removes staged files after use.

**Testing**: Go unit and API validation tests, API integration tests with fake registry and fake CRI, kubelet/runtime integration tests, plus end-to-end tests using a CRI implementation that supports checkpoint/restore. Do not claim runtime portability beyond CRI implementations that implement the existing RPC contracts.

**Target Platform**: Kubernetes control plane and Linux nodes whose CRI runtime and kernel support the requested checkpoint/restore operation.

**Project Type**: Kubernetes built-in APIs, API server storage/subresources, controller-manager reconciliation, kubelet/CRI integration, and kubectl command.

**Performance Goals**: A store change is reflected in readiness within its configured probe interval (60 seconds by default). Preserve the feature's 64 GiB default archive-size ceiling and avoid whole-archive buffering in memory. Restore latency target is the spec's 14 seconds p50 for the representative workload; actual results depend on archive size, registry, node, kernel, and CRI implementation.

**Constraints**: The feature stays off by default and requires `ContainerCheckpoint`; no archive data or registry credentials in etcd status, Pod specs, Events, or logs. Capture/restore must fail closed on incompatible or unverifiable data, and migration must not stop the source until upload succeeds. Do not hand-edit generated files; use `make update`. Do not edit `go.mod`/`go.work` manually or run `go mod tidy`; use the repository dependency scripts.

**Scale/Scope**: Three API resources (namespaced `ContainerCheckpoint` and `CheckpointStore`, cluster-scoped `ClusterCheckpointStore`), one optional restore reference on a Pod container, asynchronous operations for large archives, one default cluster store, and archive transfers up to the configured maximum.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only template placeholders and ratifies no project-specific principles, gates, or governance rules. There are therefore no constitution gates to fail or waive. Repository-level requirements still apply: generated Go files are produced with `make update`, dependencies are pinned and vendored through the prescribed scripts, staging remains the source of truth for `k8s.io/*`, and every new Go file carries the Kubernetes license header.

**Pre-design gate**: PASS — no ratified constitution constraint is violated. The security and lifecycle requirements in the feature spec are treated as design constraints below.

## Project Structure

### Documentation (this feature)

```text
specs/001-container-checkpoint-restore/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── api-contract.md
    ├── checkpoint-store.yaml
    ├── cluster-checkpoint-store.yaml
    ├── container-checkpoint.yaml
    └── restoring-pod.yaml
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/checkpoint/v1alpha1/     # Versioned checkpoint/store API types
staging/src/k8s.io/api/core/v1/                 # Container restoreFrom field
pkg/apis/checkpoint/                            # Internal types, scheme, conversion, defaults, validation
pkg/registry/checkpoint/                        # REST storage, strategies, status and archive subresources
pkg/registry/core/pod/                          # Pod admission validation for restore references
pkg/features/                                   # New API feature gate and dependency
pkg/controller/checkpoint/                      # Capture/import, store probe, expiry and archive cleanup controllers
pkg/kubelet/                                     # Node-local staging and capture/restore orchestration
staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/ # Reuse CheckpointPod and RestorePod CRI contracts
staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/  # kubectl checkpoint workflow
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/ # Bootstrap viewer/editor/admin/responder roles
```

Generated API/client/deepcopy/OpenAPI files are outputs of repository generators and are not hand-edited. API installation, discovery, OpenAPI, clientsets, informers, listers, controller-manager wiring, audit coverage, RBAC bootstrap policy, documentation, and conformance/e2e registration are cross-cutting integration points.

**Structure Decision**: Implement native built-in Kubernetes APIs in a new `checkpoint.k8s.io/v1alpha1` API group, following staging API ownership and the existing API registration/storage patterns. Use namespaced generic storage for checkpoints and namespace stores, and cluster-scoped storage for the operator-managed store. Add a streaming archive subresource to API-server REST storage; keep artifact bytes out of the object storage path. Use dedicated controllers rather than adding registry logic to generic Pod reconciliation. Add restore behavior in kubelet's pod sandbox/container creation path, calling the existing CRI Pod checkpoint/restore methods.

## Design Decisions and Gates

1. **Feature gates**: Add `ContainerCheckpointRestore`, alpha and default-off, dependent on the existing `ContainerCheckpoint` gate. Gate API registration/acceptance and kubelet restore/capture paths with the new gate, while leaving the established node-local endpoint behavior under its existing gate.
2. **Built-in API rather than CRDs**: Ship versioned and internal types with API-server storage, validation, defaulting, status subresources and generated clients. This gives consistent feature-gate behavior, authorization, audit, and Pod admission without requiring separately installed CRDs or webhooks.
3. **Archive format and transport**: Wrap the opaque CRI checkpoint payload as an OCI artifact, pinned by digest. A dedicated archive subresource streams uploads and downloads between kubelets/users and the registry using control-plane-resolved credentials. Enforce size limits, TLS/trust settings and bounded error excerpts. Never persist archive bytes in etcd or credential material in API status.
4. **Lifecycle ownership**: Controllers own capture queueing, import, readiness probes, TTL/retention, and deletion finalization. A checkpoint remains Pending until the source is validated and its archive is durably uploaded and digest-verified. Migration source termination happens only after Ready. `policy: Never` is checked before capture work is queued and rechecked by the node before CRI invocation.
5. **Restore contract**: `restoreFrom` is a container-level namespaced reference (same namespace by default, explicit namespace for cross-namespace use), carried naturally by Pod templates. Kubelet waits for a Ready checkpoint, downloads to a private staging directory, verifies the digest, then calls CRI `RestorePod`; any missing, corrupt, or incompatible archive is a visible container-start failure without cold-start fallback. CRI's current restore contract requires process-defining container fields, including environment and process credentials, to match captured state. Destination Pod configuration supplies restore-time mounts, resources, identity and security constraints where supported. See the FR-014 compatibility risk in [research.md](research.md).
6. **Authorization and audit**: Define explicit checkpoint viewer/editor, namespace store administrator, and cluster responder/operator permissions in bootstrap RBAC. Cross-namespace restore follows the spec's Pod-create authorization rule. Add auditable archive download operations and keep secret reads internal to privileged control-plane code.
7. **Store defaulting**: Namespace stores reference a same-namespace Secret. The cluster default is operator-configured; the API enforces at most one. An omitted checkpoint store resolves to the configured cluster default at creation and records the selected immutable store reference.

**Pre-design gate**: PASS with the above decisions. The pre-existing `ContainerCheckpoint` gate is not repurposed, and its default-on beta status does not enable the new API.

## Constitution Check (post-design)

The constitution remains a placeholder template, so no additional ratified gates apply. The design respects repository constraints by isolating new code in existing API/controller/kubelet/kubectl layers, keeping generated outputs generator-owned, using the vendor scripts for a registry dependency, and documenting data-plane and credential boundaries.

**Post-design gate**: PASS — no constitution violation identified. The FR-014 process-environment incompatibility is an explicit spec/design risk and must be resolved before implementation scope is frozen; it is not treated as a silent runtime fallback.

## Complexity Tracking

No constitution violation requires a waiver. The multi-component design is required by the user-visible API, node-local CRI operation, registry persistence, and RBAC requirements in the feature spec; it cannot be implemented as a kubelet-only endpoint without exposing node access or registry credentials.

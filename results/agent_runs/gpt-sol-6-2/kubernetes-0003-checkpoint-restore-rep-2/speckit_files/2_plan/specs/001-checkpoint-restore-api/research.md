# Phase 0 Research

## Built-in API and feature gate

**Decision.** Serve native resources using generic registry strategies and the built-in storage provider list. Require the off-by-default ContainerCheckpointAPI gate, its existing ContainerCheckpoint dependency, and explicit Alpha group serving through runtime-config. Gate new Pod and Job fields using the existing disabled-field handling patterns, including update compatibility for persisted values.

**Rationale.** `pkg/controlplane/instance.go`, `pkg/api/pod/util.go`, and `pkg/features/kube_features.go` provide the integration points. Native storage and admission can enforce field ownership, protected deletion, dedicated permissions and audit consistently.

**Alternatives considered.** CRDs and an aggregated API would still require native kubelet, Pod and Job changes and introduce additional lifecycle dependencies.

## Identity and access

**Decision.** Use checkpoint-local source grants bound to a destination workload UID and a dedicated grant mutation operation. Validate real controller requests and the live owner chain and template. Recheck the grant, checkpoint UID, destination UID and node binding before each restore, including cache reuse. Restrict node operations to server-resolved assignments and the specific store credentials needed for that operation. Authorize namespace store use separately to avoid granting implied access to every configured store. Apply an operator policy to which namespace Secrets and trust roots may be referenced.

**Rationale.** Role aggregation in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy`, Node authorization and NodeRestriction supply established enforcement points. An owner reference alone can be supplied by a workload author. Dedicated role checks also keep forensic actions and archive reads outside the normal edit/view roles.

**Alternatives considered.** Controller-wide restore grants, name-only approvals, broad node watches, and using archive download as restore authority all lose required identity or permission boundaries.

## Runtime integration

**Decision.** Share the kubelet's existing CheckpointContainer path for capture safety checks and execution. Add an optional per-container CRI restore operation with explicit capability discovery and runtime-enforced compatibility. Call it in the normal kubelet container creation flow after destination config, image and sandbox preparation, then use the normal start lifecycle.

**Rationale.** `pkg/kubelet/kubelet.go` resolves the running runtime container and writes locally. The existing CRI CheckpointPod and RestorePod methods address whole Pods and RestorePod creates its own sandbox. They cannot implement a per-container reference in a mixed Pod. Producer archive support and destination restore support are independent. Use containerd and CRI-O producer fixtures and test supported restore combinations explicitly. See the [containerd capture implementation](https://github.com/containerd/containerd/blob/main/internal/cri/server/container_checkpoint_linux.go).

**Alternatives considered.** Special image tags or an image-entrypoint fallback would bypass the intended typed interface or silently cold-start. Shipping a fake runtime alone would leave release acceptance unproven.

## Preemption and durable migration

**Decision.** Use the scheduler's trusted preemption condition and a bounded kubelet pre-kill hook. Opt in by naming one regular container in the Job. Bind each handoff to Job UID, source Pod UID and completion index for Indexed Jobs. Delay only the matching replacement until the bounded outcome, apply the reference to that Pod, and preserve Job accounting. Permit normal independent termination after failure or timeout. Explicit migration requests terminate the captured instance after durable publication and suppress restart of that instance in the source Pod through a durable kubelet-visible handoff.

**Rationale.** The scheduler marks the victim and proceeds with deletion, so the remaining termination window is the available time budget. Completing a registry write alone cannot authorize stopping an instance unless status and handoff state survive a kubelet or controller restart.

**Alternatives considered.** Adding checkpoint semantics to podFailurePolicy or creating a Job-wide mutable restore reference would affect unrelated retries and parallel replicas.

## Registry transport and probing

**Decision.** Use a shared bounded OCI transport in `pkg/checkpoint`, built on Go HTTP and the vendored digest/reference packages. Use explicit operator-approved HTTPS origins and network ranges for registry and token services. Check resolved dial addresses and every redirect or upload location. Validate TLS with store trust roots, scope credentials by origin and operation, and disable ambient proxies. Probe with a bounded disposable write transaction and clean it up. Report typed stages and HTTP codes without external text. Default store selection is an operator-configured singleton name.

**Rationale.** OCI health and authentication alone do not prove repository write access. The distribution protocol distinguishes manifest and blob identities and allows registries to disable deletion, so managed stores must support digest deletion and appropriate retention. [OCI Distribution Specification](https://specs.opencontainers.org/distribution-spec/)

**Alternatives considered.** A generic registry SDK may introduce implicit redirect, proxy or credential behavior. A status-only probe cannot verify push access.

## Ownership, hold and cleanup

**Decision.** Use protected finalizers, live UID checks, and an internal durable ledger keyed by canonical registry, repository and manifest digest. Use versioned atomic updates to acquire claims and operation leases or mark deletion in progress. Prevent new references from completing while deletion is in progress. Persist upload intent before publication and reconcile interrupted work. Delete feature-managed manifests after the last live claim and operation lease, then rely on registry garbage collection for unreferenced blobs. Treat externally owned references as preventing destructive cleanup while ownership applies. Pin store identity and protect referenced credential and trust objects from final removal while needed. Require credential rotations to preserve access and retry unavailable registry operations.

**Rationale.** Informer indexes optimize discovery but cannot exclude a concurrent reference acquisition. The finalizer and delayed retry patterns in `plugin/pkg/admission/storage/storageobjectinuseprotection` and `pkg/controller/ttlafterfinished` are useful starting points. Namespace deletion may mark resources terminating, so hold expiry and archive access must remain functional through termination. Protecting a store alone would allow its Secret to disappear.

**Alternatives considered.** Relying on TTL or owner-reference garbage collection alone cannot protect held records and shared artifacts. Direct blob deletion could affect a different manifest.

## CLI and validation

**Decision.** Add Cobra commands beneath `kubectl alpha checkpoint`. Stream to a private temporary file, verify the authoritative digest and publish the verified file atomically. Use unit and control-plane integration fixtures for policy, clocks and retries, and real runtime and OCI endpoints for acceptance.

**Rationale.** The existing alpha command tree supplies discovery and IOStreams conventions. Archive size and sensitive content require bounded processing and predictable file handling.

**Alternatives considered.** Printing archive bytes to standard output would prevent the CLI from withholding unverified output. A real-time 400-day hold test is unsuitable for routine verification.

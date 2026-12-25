# Implementation Plan: Just-in-Time Workload Access

**Feature** `001-jit-workload-access` · **Checkout** detached at `d576041686e` · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add a default-off native access API that binds independent human approval to individual streaming connections. Keep authority, session accounting and recordings in the control plane. Ordinary kubectl clients continue to address pod streaming endpoints. A grant-specific endpoint reaches the operator-managed node debug pod.

## Technical Context

| Item | Design |
|---|---|
| Language and dependencies | Go 1.27.0 per root go.mod. Kubernetes apimachinery, generic apiserver, client-go, component-base metrics, existing streaming transports and Cobra. |
| Storage | Native namespaced resources and private records in the configured Kubernetes etcd backend. Require atomic compare-and-write across the grant, immutable history and session manifest on admission and lifecycle transitions. Use a group-specific storage adapter with the configured codecs, encryption transformer, key prefixes and watch semantics. Co-locate transactional records on the same backend and reject incompatible split storage configuration at startup. |
| Platform and delivery | kube-apiserver, kube-controller-manager and kubectl. Linux diagnostics pods on approved nodes. Enable API serving, feature gates and WorkloadAccess authorization explicitly. |
| Correctness and performance | Under two minutes to first prompt with reviewer available. Zero admissions after termination. Disconnect within 30 seconds even during watch loss. Charge exactly one opened session and durably record every admitted stream. |
| Scale and limits | Multiple API servers, concurrent responders, 8-hour outer window, 30-day default retention, compressed chunks at most 256 KiB. Measure write latency, recording throughput, storage growth and relay memory under concurrent slow viewers and high-output shells. Bound buffering per connection and apply backpressure. |
| Testing | Go unit and race tests, real-etcd integration with two API servers, kubelet transport interoperability and kubectl end-to-end drills. Exercise gate-off and unenrolled namespaces as controls. |

## Constitution Check

The supplied constitution is an unratified template. It defines no project-specific gates. Before research, the proposed work fit the repository constraints for native Go APIs, staging ownership and generated code. After design, staging packages depend only on published staging modules, control-plane integration resides in the root module and generated clients, schemas and conversions come from `make update`. New Go files require project boilerplate. No dependency changes are planned. Both reviews pass.

## Project Structure

### Documentation

[Research decisions](research.md) · [Data model](data-model.md) · [API and CLI contracts](contracts/access.md) · [Validation and migration](quickstart.md)

### Source code

| Location (new directories where needed) | Responsibility |
|---|---|
| staging/src/k8s.io/api/access/v1alpha1, pkg/apis/access | External and internal types, registration, conversion, defaulting, validation. Generate client-go clients, informers, apply configurations, discovery and OpenAPI via repository generators. |
| pkg/features, pkg/registry/access, pkg/controlplane/apiserver | Register versioned gate and REST storage, strategies, transactional persistence, guarded read-only evidence. |
| pkg/kubeapiserver/{authenticator,authorizer,options}, pkg/registry/core/pod/rest | Configure restricted credential authentication, authorizer, live matching and compulsory relay. Inject shared grant logic into connect handlers. |
| staging/src/k8s.io/apiserver/pkg/util/proxy, staging/src/k8s.io/streaming | Protocol adapters and generic stream hooks. Keep access-specific policy and storage out of staging transport packages. |
| pkg/controller/workloadaccess, cmd/kube-controller-manager | Reconcile expiry, notification, escalation, node pods, reservations, incomplete recordings and retention. |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy | Bootstrap and aggregate roles. Bind controller and node privileges separately. |
| staging/src/k8s.io/kubectl/pkg/cmd/access | Register gated commands, bounded replay and request/history formatting. |
| test/integration/workloadaccess, test/e2e/auth | Concurrent admission, security and failure cases with real storage, identity and transport. |

## Design sequence and acceptance gates

1. Establish API, server-owned transitions and role checks (FR-001–005, 007–009). Verify write conflicts, immutable identities, ownership and time calculations before connecting the authorizer.
2. Integrate authorization, revision-fenced session opening and evidence relay (FR-006, 011, 015). Negotiate both ends with interaction gated. Establish an upstream stream only with payload and command execution gated until commit. For exec, connecting to kubelet may itself start the command. Negotiate client transport and recorder first, reserve capacity, and treat upstream acceptance of command execution as opening. Preserve an indeterminate start as a fenced reservation on transport loss until reconciled. Validate this boundary for each protocol before enabling Alpha. A strict exactly-once open across arbitrary crashes requires authoritative upstream evidence: if the existing protocol cannot distinguish accepted from never opened, report that limitation as a release blocker.
3. Add bounded live checks, credential isolation and node routing (FR-007, 010, 013). Enforce the deadline locally and refresh a short authorization lease on authoritative reads at least every ten seconds. A failed refresh closes the relay before 30 seconds. A normal revision change preserves an open session unless the grant ends. Pin both ends to session identities.
4. Deliver evidence retention, lifecycle reconciliation, CLI and operator workflows (FR-012, 014–015). Exercise each story and measured outcome in the quickstart. Gate release on recording durability, fail-closed partitions, stable session identities and compatibility with both streaming protocols.

## Complexity Tracking

No constitution exceptions. Cross-key transactional storage and the terminating relay are the principal implementation costs. Prototype their failure semantics before building dependent workflows.
